"""Restore a real GLPI/MySQL application across two disposable CI machines."""

import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

from applications import check, deploy, mysql_ready, probe, secret
from lab import HTTPS_PORT, TEMP, docker, require_job_swarm, service_container, wait

VOLUMES = ("mysql-vol", "glpi_glpi-vol")
ORIGIN = f"https://glpi.swarm.test:{HTTPS_PORT}"
TRANSFER = TEMP / "fresh-restore-transfer"
BUNDLE = TEMP / "dr-bundle"
HELPER = "wordpress:7.2.0-php8.4-apache@sha256:00612fa4596cd40e43a7f193c72286bb78019f175f37c00d7ed41be40c0454f3"


def utc():
    return datetime.now(timezone.utc).isoformat()


def run(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def save(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


def machine():
    identity = {name: hashlib.sha256(Path(path).read_bytes()).hexdigest() for name, path in (
        ("machine_id_sha256", "/etc/machine-id"),
        ("boot_id_sha256", "/proc/sys/kernel/random/boot_id"))}
    # An OS image may clone /etc/machine-id. Require the VM UUID and boot ID,
    # rather than treating that image-level identifier as unique to a runner.
    vm_id = subprocess.check_output(["sudo", "cat", "/sys/class/dmi/id/product_uuid"]).strip()
    if not re.fullmatch(rb"[0-9a-fA-F-]{36}", vm_id) or vm_id.replace(b"-", b"") == b"0" * 32:
        raise RuntimeError("A valid VM identity is required")
    identity["vm_id_sha256"] = hashlib.sha256(vm_id.lower()).hexdigest()
    return identity


def prepare():
    if os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted" or os.environ.get("GITHUB_ACTIONS") != "true":
        raise RuntimeError("Only disposable GitHub-hosted machines may run this drill")
    if docker("info", "--format", "{{.Swarm.LocalNodeState}}") != "inactive":
        raise RuntimeError("Refusing an existing Swarm")
    for volume in VOLUMES:
        if subprocess.run(["docker", "volume", "inspect", volume], capture_output=True).returncode == 0:
            raise RuntimeError("Destination is not fresh: an application volume already exists")
    password = os.environ.pop("CI_DR_RESTIC_PASSWORD", "")
    if len(password) < 32:
        raise RuntimeError("Configure the CI_DR_RESTIC_PASSWORD repository secret first")
    private = TEMP / "dr-private"
    private.mkdir(mode=0o700)
    key = private / "restic-password"
    key.write_text(password)
    key.chmod(0o600)
    os.environ.update(RESTIC_PASSWORD_FILE=str(key),
                      RESTIC_REPOSITORY=str(TRANSFER / "repository"), BACKUP_HELPER_IMAGE=HELPER)
    Path("dist").mkdir(exist_ok=True)


def bootstrap(stage):
    images = {}
    references = {"edge": Path("docs/evidence/v1.1.0/edge.digest.txt").read_text().strip(),
                  "glpi": re.search(r"image: (\S+)", Path("glpi/glpi.stack.yml").read_text())[1],
                  "mysql": re.search(r"image: (\S+)", Path("mysql-stack/mysql-stack.yml").read_text())[1]}
    for kind, ref in references.items():
        run("docker", "pull", ref, stdout=subprocess.DEVNULL)
        images[kind] = docker("image", "inspect", ref, "--format", "{{.Id}}")
        if kind == "edge":
            docker("tag", ref, "ito/edge:ci")
    os.environ["USE_CANDIDATES"] = "true"
    with Path(f"dist/fresh-{stage}-smoke.log").open("w") as log:
        run("scripts/smoke.sh", "catalog", stdout=log)
    require_job_swarm()
    return {**machine(), "swarm_id": docker("info", "--format", "{{.Swarm.Cluster.ID}}"), "image_ids": images}


def sql(statement):
    cid = wait("MySQL health", mysql_ready, 240)
    try:
        return docker("exec", "-i", cid, "sh", "-ec",
                      'MYSQL_PWD="$(cat /run/secrets/MYSQL_PRIME_ROOT_PASSWORD)" exec mysql -uroot -N -B',
                      data=statement.encode())
    except RuntimeError:
        raise RuntimeError("GLPI database operation failed; private input omitted") from None


def database(credentials, initialize=False):
    require_job_swarm()
    networks = set(re.findall(r"^  (db-[a-z-]+|mysql-net):$", Path("mysql-stack/mysql-stack.yml").read_text(), re.M))
    for network in sorted(networks):
        docker("network", "create", "--driver", "overlay", "--internal", "--opt", "encrypted", network)
    secret("MYSQL_PRIME_ROOT_PASSWORD", credentials["mysql"])
    deploy("mysql-stack", "mysql-stack/mysql-stack.yml")
    wait("MySQL health", mysql_ready, 240)
    if initialize:
        sql("CREATE DATABASE glpi; CREATE USER 'glpi'@'%' IDENTIFIED BY '" + credentials["glpi_db"]
            + "'; GRANT ALL ON glpi.* TO 'glpi'@'%';")
    deploy("glpi", "glpi/glpi.stack.yml")
    check("glpi", "/", b"glpi")
    if initialize:
        cid = wait("GLPI running", lambda: service_container("glpi_glpi"))
        # Keep the database password out of process arguments and CI error logs.
        install = r'''
$a=json_decode(stream_get_contents(STDIN),true,512,JSON_THROW_ON_ERROR);
$_SERVER['argv']=['bin/console','database:install','--no-interaction','--db-host=mysql-stack_db',
    '--db-name=glpi','--db-user=glpi','--db-password='.$a['glpi_db'],'--default-language=en_GB'];
require 'bin/console';
'''
        try:
            docker("exec", "-i", "--user", "www-data", "--workdir", "/var/www/glpi", cid,
                   "php", "-r", install, data=json.dumps(credentials).encode())
            password_hash = docker("exec", "-i", cid, "php", "-r",
                                   "echo password_hash(stream_get_contents(STDIN), PASSWORD_DEFAULT);",
                                   data=credentials["admin"].encode())
        except RuntimeError as error:
            diagnostic = str(error)
            for value in credentials.values():
                diagnostic = diagnostic.replace(value, "[REDACTED]")
            raise RuntimeError("GLPI installation failed: " + diagnostic) from None
        if not re.fullmatch(r"[a-zA-Z0-9$./]+", password_hash):
            raise RuntimeError("Unexpected password hash encoding")
        sql("USE glpi; UPDATE glpi_users SET name='recoveryadmin', password='" + password_hash
            + "', password_last_update=NOW(), language='en_GB' WHERE name='glpi'; "
            "UPDATE glpi_users SET is_active=0 WHERE name IN ('tech','normal','post-only'); "
            "UPDATE glpi_configs SET value='1' WHERE context='core' AND name IN "
            "('enable_api','enable_api_login_credentials'); "
            "INSERT INTO glpi_apiclients (name,is_active) VALUES ('Disposable recovery drill',1);")
        print("PASS GLPI installed; default accounts rotated or disabled", flush=True)
    check("glpi", "/", b"login_name")


def http(method, path, headers=None, payload=None, form=None):
    args = ["curl", "--silent", "--show-error", "--max-time", "30", "--noproxy", "*",
            "--cacert", str(TEMP / "lab-ca.crt"), "--resolve", f"glpi.swarm.test:{HTTPS_PORT}:127.0.0.1",
            "--request", method, "--header", "@-", "--write-out", "\n%{http_code}"]
    if payload is not None:
        args += ["--data-binary", json.dumps(payload)]
    for field in form or []:
        args += ["--form", field]
    args.append(ORIGIN + path)
    values = {"Content-Type": "application/json", **(headers or {})} if not form else (headers or {})
    response = subprocess.run(args, input="".join(f"{k}: {v}\n" for k, v in values.items()).encode(), capture_output=True)
    if response.returncode:
        raise RuntimeError("GLPI HTTPS request failed")
    body, _, code = response.stdout.rpartition(b"\n")
    return int(code), body


class API:
    def __init__(self, credentials):
        from base64 import b64encode
        token = b64encode(("recoveryadmin:" + credentials["admin"]).encode()).decode()
        code, body = http("GET", "/apirest.php/initSession", {"Authorization": "Basic " + token})
        if code != 200:
            raise RuntimeError(f"Original GLPI API login failed: HTTP {code}")
        self.headers = {"Session-Token": json.loads(body)["session_token"]}

    def request(self, method, path, payload=None, expected=200, form=None):
        code, body = http(method, "/apirest.php/" + path, self.headers, payload, form)
        if code != expected:
            # Error response bodies may include session details; never publish them.
            raise RuntimeError(f"GLPI {method} {path.split('?')[0]}: HTTP {code}, expected {expected}")
        return json.loads(body)

    def ticket(self, title, content):
        result = self.request("POST", "Ticket", {"input": {"name": title, "content": content,
                              "entities_id": 0, "type": 1, "urgency": 3, "impact": 3}}, expected=201)
        return {"id": int(result["id"]), "status": 201}

    def verify(self, protected):
        ticket = self.request("GET", f"Ticket/{protected['ticket_id']}")
        if ticket["name"] != "Protected recovery ticket" or protected["marker"] not in ticket["content"]:
            raise RuntimeError("Restored GLPI ticket differs")
        link = self.request("GET", f"Document_Item/{protected['link_id']}")
        if (link["itemtype"] != "Ticket" or int(link["items_id"]) != protected["ticket_id"]
                or int(link["documents_id"]) != protected["document_id"]):
            raise RuntimeError("Ticket attachment association differs")
        code, data = http("GET", f"/apirest.php/Document/{protected['document_id']}?alt=media", self.headers)
        if code != 200 or hashlib.sha256(data).hexdigest() != protected["upload_sha256"]:
            raise RuntimeError("Restored GLPI attachment bytes differ")
        print("PASS protected ticket, attachment association and downloaded-file SHA-256", flush=True)


def browser_proof(credentials, prefix, ticket_id):
    with sync_playwright() as tool:
        browser = tool.chromium.launch(channel="chrome", args=[
            "--ignore-certificate-errors-spki-list=" + (TEMP / "edge.spki").read_text().strip(),
            "--host-resolver-rules=MAP *.swarm.test 127.0.0.1"])
        page = browser.new_page(viewport={"width": 1600, "height": 1000}, device_scale_factor=1)
        page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(ORIGIN + "/") else route.abort())
        try:
            page.goto(ORIGIN + "/")
            page.locator("#login_name").fill("recoveryadmin")
            page.locator("#login_password").fill(credentials["admin"])
            page.locator("button[name=submit]").click()
            page.wait_for_url("**/front/central.php**")
        except Exception:
            browser.close()
            raise RuntimeError("Original GLPI browser login failed; private input omitted") from None
        page.goto(ORIGIN + "/front/ticket.php")
        page.get_by_text("Protected recovery ticket", exact=True).first.wait_for()
        page.screenshot(path=f"dist/{prefix}-glpi-tickets.png", full_page=True)
        page.goto(ORIGIN + f"/front/ticket.form.php?id={ticket_id}")
        page.get_by_text(re.compile(r"protected-[0-9a-f]{24}")).first.wait_for()
        page.screenshot(path=f"dist/{prefix}-glpi-ticket.png", full_page=True)
        browser.close()
        print("PASS original GLPI browser login and ticket views", flush=True)


def stop_writers():
    require_job_swarm()
    docker("service", "scale", "--detach", "glpi_glpi=0", "mysql-stack_db=0")
    wait("stopped volume writers", lambda: all(not docker("ps", "-q", "--filter", "volume=" + v) for v in VOLUMES), 180)


def start_writers():
    docker("service", "scale", "--detach", "mysql-stack_db=1", "glpi_glpi=1")
    wait("MySQL restart", mysql_ready, 240)
    check("glpi", "/", b"login_name")


def source():
    prepare()
    TRANSFER.mkdir(mode=0o700)
    identity = bootstrap("source")
    for volume in VOLUMES:
        docker("volume", "create", volume)
    credentials = {name: secrets.token_hex(24) for name in ("mysql", "glpi_db", "admin")}
    database(credentials, initialize=True)
    marker = "protected-" + secrets.token_hex(12)
    upload = "Uploaded application file: " + marker + "\n"
    api = API(credentials)
    ticket = api.ticket("Protected recovery ticket", marker)
    attachment = TEMP / "recovery-proof.txt"
    attachment.write_text(upload)
    document = api.request("POST", "Document", expected=201, form=[
        'uploadManifest=' + json.dumps({"input": {"name": "Recovery proof attachment", "_filename": [attachment.name]}}) + ';type=application/json',
        'filename[0]=@' + str(attachment)])
    link = api.request("POST", "Document_Item", {"input": {"documents_id": document["id"],
                       "itemtype": "Ticket", "items_id": ticket["id"]}}, expected=201)
    protected = {"commit": os.environ["GITHUB_SHA"], "run_id": os.environ["GITHUB_RUN_ID"],
                 "source": identity, "marker": marker, "ticket_id": ticket["id"],
                 "document_id": int(document["id"]), "link_id": int(link["id"]),
                 "upload_sha256": hashlib.sha256(upload.encode()).hexdigest()}
    api.verify(protected)
    stop_writers()
    protected["checkpoint_at"] = utc()
    run("scripts/volume-backup.sh", "default", str(BUNDLE), *VOLUMES)
    save(BUNDLE / "credentials.json", credentials)
    save(BUNDLE / "protected.json", protected)
    with (BUNDLE / "SHA256SUMS").open("a") as sums:
        for name in ("credentials.json", "protected.json"):
            sums.write(f"{hashlib.sha256((BUNDLE/name).read_bytes()).hexdigest()}  {name}\n")
    run("restic", "init", stdout=subprocess.DEVNULL)
    run("scripts/backup-store.sh", str(BUNDLE), stdout=subprocess.DEVNULL)
    snapshot, = json.loads(subprocess.check_output(["restic", "snapshots", "--json"]))
    shutil.rmtree(BUNDLE)
    start_writers()
    api = API(credentials)
    lost = api.ticket("Written after backup - expected loss", "Deliberately outside the recovery point.")
    api.request("GET", f"Ticket/{lost['id']}")
    browser_proof(credentials, "source", protected["ticket_id"])
    incident = utc()
    stop_writers()
    docker("service", "scale", "--detach", "traefik_RP=0", "mysql-stack_phpmyadmin=0")
    for volume in VOLUMES:
        # Swarm retains stopped task containers; they still hold volume refs.
        # Remove only this drill's stopped application/database tasks, never force.
        for cid in docker("ps", "-aq", "--filter", "volume=" + volume).split():
            info = json.loads(docker("inspect", cid))[0]
            owner = info["Config"]["Labels"].get("com.docker.swarm.service.name")
            if info["State"]["Running"] or owner not in {"glpi_glpi", "mysql-stack_db"}:
                raise RuntimeError("Refusing to remove a container outside the stopped drill workloads")
            result = subprocess.run(["docker", "rm", cid], capture_output=True)
            if result.returncode and subprocess.run(["docker", "inspect", cid], capture_output=True).returncode == 0:
                raise RuntimeError("Stopped drill container could not be removed")
        docker("volume", "rm", volume)
    wait("source endpoint unavailable", lambda: probe("glpi")[0] == 0)
    result = {**protected, "incident_at": incident, "snapshot": snapshot["id"],
              "bundle_path": str(BUNDLE), "post_backup_record": lost, "source_volumes_removed": True,
              "scope": "Synthetic GLPI/MySQL state; two source volumes deleted before transfer"}
    save(TRANSFER / "source.json", result)
    save(Path("dist/fresh-source.json"), result)
    print("PASS source ticket, attachment and original login verified", flush=True)
    print("PASS encrypted checkpoint created; one later record intentionally excluded", flush=True)
    print("PASS source application volumes removed and source endpoint unavailable", flush=True)


def restore():
    started = time.monotonic()
    prepare()
    source_report = json.loads((TRANSFER / "source.json").read_text())
    if source_report["commit"] != os.environ["GITHUB_SHA"] or source_report["run_id"] != os.environ["GITHUB_RUN_ID"]:
        raise RuntimeError("Recovery artifact belongs to a different workflow execution")
    destination_machine = machine()
    save(Path("dist/fresh-destination-machine.json"), destination_machine)
    if (not source_report["source_volumes_removed"]
            or any(destination_machine[key] == source_report["source"][key]
                   for key in ("vm_id_sha256", "boot_id_sha256"))):
        raise RuntimeError("A different fresh machine and removed source volumes are required")
    run("restic", "check", stdout=subprocess.DEVNULL)
    target = TEMP / "fresh-restored"
    run("scripts/backup-restore.sh", source_report["snapshot"], str(target), stdout=subprocess.DEVNULL)
    source_path = Path(source_report["bundle_path"])
    if not source_path.is_absolute() or ".." in source_path.parts or source_path.name != "dr-bundle":
        raise RuntimeError("Unexpected archive root")
    bundle = target / source_path.relative_to("/")
    run("sha256sum", "--check", "--strict", "SHA256SUMS", cwd=bundle)
    protected = json.loads((bundle / "protected.json").read_text())
    if any(source_report[k] != v for k, v in protected.items()):
        raise RuntimeError("Source evidence differs from encrypted checkpoint")
    credentials = json.loads((bundle / "credentials.json").read_text())
    identity = bootstrap("restore")
    if identity["swarm_id"] == protected["source"]["swarm_id"] or identity["image_ids"] != protected["source"]["image_ids"]:
        raise RuntimeError("Expected a new Swarm with the same immutable images")
    run("scripts/volume-restore.sh", "default", str(bundle), *VOLUMES)
    # A second invocation must fail before overwriting either recovered volume.
    duplicate = subprocess.run(["scripts/volume-restore.sh", "default", str(bundle), *VOLUMES], capture_output=True)
    if duplicate.returncode == 0 or b"Refusing to overwrite existing volume" not in duplicate.stderr:
        raise RuntimeError("Existing-volume overwrite guard failed")
    database(credentials)
    api = API(credentials)
    api.verify(protected)
    code, _ = http("GET", f"/apirest.php/Ticket/{source_report['post_backup_record']['id']}", api.headers)
    if code != 404:
        raise RuntimeError(f"Expected absent post-backup ticket: HTTP {code}")
    new_post = api.ticket("Written after fresh-machine recovery", "Authenticated recovery write persisted.")
    browser_proof(credentials, "restored", protected["ticket_id"])
    stop_writers()
    start_writers()
    api = API(credentials)
    api.verify(protected)
    new_ticket = api.request("GET", f"Ticket/{new_post['id']}")
    if new_ticket["name"] != "Written after fresh-machine recovery" or "persisted" not in new_ticket["content"]:
        raise RuntimeError("New GLPI ticket did not persist after restart")
    browser_proof(credentials, "restarted", protected["ticket_id"])
    verified_at = utc()
    rto = (datetime.fromisoformat(verified_at) - datetime.fromisoformat(source_report["incident_at"])).total_seconds()
    rpo = (datetime.fromisoformat(source_report["incident_at"]) - datetime.fromisoformat(protected["checkpoint_at"])).total_seconds()
    budgets = {"rto_seconds": int(os.environ.get("DR_RTO_BUDGET_SECONDS", "1200")),
               "rpo_seconds": int(os.environ.get("DR_RPO_BUDGET_SECONDS", "600"))}
    if not (0 < rto <= budgets["rto_seconds"] and 0 < rpo <= budgets["rpo_seconds"]):
        raise RuntimeError(f"Lab recovery budget exceeded: RTO {rto:.3f}s, checkpoint age {rpo:.3f}s")
    result = {"commit": os.environ["GITHUB_SHA"], "run_id": os.environ["GITHUB_RUN_ID"],
              "source": protected["source"], "destination": identity,
              "checkpoint_at": protected["checkpoint_at"], "incident_at": source_report["incident_at"],
              "verified_at": verified_at, "rto_seconds": round(rto, 3),
              "observed_rpo_window_seconds": round(rpo, 3), "lab_budgets": budgets,
              "destination_execution_seconds": round(time.monotonic() - started, 3),
              "lost_post_backup_records": 1, "ticket_id": protected["ticket_id"],
              "document_id": protected["document_id"], "attachment_link_verified": True, "restored_upload_sha256": protected["upload_sha256"],
              "original_login_verified": True, "authenticated_write_http": new_post["status"],
              "post_restore_restart_verified": True, "existing_volume_overwrite_refused": True,
              "source_volumes_removed": True, "restored_volumes": list(VOLUMES),
              "scope": "GLPI/MySQL on a separate hosted VM; synthetic state and local TLS"}
    save(Path("dist/fresh-restore.json"), result)
    print("PASS independent machine and new Swarm identity", flush=True)
    print("PASS original ticket, attachment association and file hash and administrator login", flush=True)
    print("PASS authenticated HTTP 201 write persisted after database/application restart", flush=True)
    print("PASS one post-backup ticket lost, matching the defined recovery point", flush=True)
    print("PASS existing-volume overwrite refused", flush=True)
    print(f"RTO {rto:.3f}s; observed recovery-point window {rpo:.3f}s", flush=True)
    print("RTO includes source loss, artifact transfer, runner queue, restore and application checks", flush=True)
    print("Scope: GLPI/MySQL only; lab budgets are not production guarantees", flush=True)


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("source", "restore"):
        raise SystemExit("Usage: glpi-restore.py source|restore")
    {"source": source, "restore": restore}[sys.argv[1]]()
