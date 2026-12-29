"""Restore a real WordPress/MySQL application across two disposable CI machines."""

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

VOLUMES = ("mysql-vol", "awka-wp")
ORIGIN = f"https://awka-wp.swarm.test:{HTTPS_PORT}"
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
    return {name: hashlib.sha256(Path(path).read_bytes()).hexdigest() for name, path in (
        ("machine_id_sha256", "/etc/machine-id"),
        ("boot_id_sha256", "/proc/sys/kernel/random/boot_id"))}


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
    for kind in ("edge", "wordpress"):
        ref = Path(f"docs/evidence/v1.1.0/{kind}.digest.txt").read_text().strip()
        run("docker", "pull", ref, stdout=subprocess.DEVNULL)
        images[kind] = docker("image", "inspect", ref, "--format", "{{.Id}}")
        if kind == "edge":
            docker("tag", ref, "ito/edge:ci")
        else:
            os.environ["WORDPRESS_IMAGE"] = ref
    os.environ["USE_CANDIDATES"] = "true"
    with Path(f"dist/fresh-{stage}-smoke.log").open("w") as log:
        run("scripts/smoke.sh", "catalog", stdout=log)
    require_job_swarm()
    return {**machine(), "swarm_id": docker("info", "--format", "{{.Swarm.Cluster.ID}}"), "image_ids": images}


def database(credentials, initialize=False):
    require_job_swarm()
    networks = set(re.findall(r"^  (db-[a-z-]+|mysql-net):$", Path("mysql-stack/mysql-stack.yml").read_text(), re.M))
    for network in sorted(networks):
        docker("network", "create", "--driver", "overlay", "--internal", "--opt", "encrypted", network)
    secret("MYSQL_PRIME_ROOT_PASSWORD", credentials["mysql"])
    secret("awka-wp-db-password", credentials["wordpress_db"])
    deploy("mysql-stack", "mysql-stack/mysql-stack.yml")
    cid = wait("MySQL running with restored or initialized state", mysql_ready, 240)
    if initialize:
        statement = ("CREATE DATABASE awkawp; CREATE USER 'awkawp'@'%' IDENTIFIED BY '"
                     + credentials["wordpress_db"] + "'; GRANT ALL ON awkawp.* TO 'awkawp'@'%';")
        try:
            docker("exec", "-i", cid, "sh", "-ec",
                   'MYSQL_PWD="$(cat /run/secrets/MYSQL_PRIME_ROOT_PASSWORD)" exec mysql -uroot',
                   data=statement.encode())
        except RuntimeError:
            raise RuntimeError("Database bootstrap failed") from None
    deploy("awka-wp", "wordpress-apps/awka-wp/awka-wp.stack.yml",
           Path("wordpress-apps/awka-wp/sample.env").read_text())
    if initialize:
        check("awka-wp", "/wp-admin/install.php?step=1", b"weblog_title")
    else:
        check("awka-wp", "/wp-login.php", b"user_login")


PHP = r'''
$a=json_decode(stream_get_contents(STDIN),true,512,JSON_THROW_ON_ERROR);
$_SERVER['HTTP_HOST']=$a['host']; $_SERVER['HTTPS']='on';
$_SERVER['SERVER_PORT']=$a['port']; $_SERVER['REQUEST_METHOD']='GET';
define('WP_INSTALLING',$a['action']==='install');
require '/var/www/html/wp-load.php';
if($a['action']==='install') {
    require '/var/www/html/wp-admin/includes/upgrade.php';
    wp_install('Fresh-machine recovery drill','recoveryadmin','recovery@example.invalid',false,'',$a['password']);
    update_option('home',$a['origin']); update_option('siteurl',$a['origin']);
    update_option('admin_email_lifespan',time()+DAY_IN_SECONDS);
}
$user=get_user_by('login','recoveryadmin');
if(!$user) { throw new Exception('Missing restored administrator'); }
wp_set_current_user($user->ID);
if($a['action']==='install' || $a['action']==='post') {
    $id=wp_insert_post(['post_title'=>$a['title'],'post_name'=>$a['slug'],
        'post_content'=>$a['content'],'post_status'=>'publish','post_author'=>$user->ID],true);
    if(is_wp_error($id)) { throw new Exception('Post insert failed'); }
    $out=['post_id'=>$id];
    if($a['action']==='install') {
        $file=wp_upload_bits('recovery-proof.txt',null,$a['upload']);
        if($file['error']) { throw new Exception('Upload creation failed'); }
        $out['upload_url']=$file['url'];
    }
} else {
    $post=get_page_by_path($a['slug'],OBJECT,'post');
    $out=['exists'=>(bool)$post,'content'=>$post ? $post->post_content : null];
}
echo json_encode($out,JSON_THROW_ON_ERROR);
'''


def wordpress(action, **data):
    args = {"action": action, "host": urlsplit(ORIGIN).netloc, "port": HTTPS_PORT, "origin": ORIGIN, **data}
    cid = wait("WordPress task", lambda: service_container("awka-wp_wp"))
    try:
        return json.loads(docker("exec", "-i", cid, "php", "-r", PHP, data=json.dumps(args).encode()))
    except (RuntimeError, json.JSONDecodeError):
        raise RuntimeError("WordPress data operation failed; private input omitted") from None


def browser_proof(credentials, filename, create=False):
    with sync_playwright() as tool:
        browser = tool.chromium.launch(channel="chrome", args=[
            "--ignore-certificate-errors-spki-list=" + (TEMP / "edge.spki").read_text().strip(),
            "--host-resolver-rules=MAP *.swarm.test 127.0.0.1"])
        page = browser.new_page(viewport={"width": 1500, "height": 950}, device_scale_factor=1)
        page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(ORIGIN + "/") else route.abort())
        try:
            page.goto(ORIGIN + "/wp-login.php")
            page.locator("#user_login").fill("recoveryadmin")
            page.locator("#user_pass").fill(credentials["admin"])
            page.locator("#wp-submit").click()
            page.wait_for_url("**/wp-admin/**")
            page.locator("#wpadminbar").wait_for()
        except Exception:
            browser.close()
            raise RuntimeError("Original application login did not succeed") from None
        result = None
        if create:
            result = page.evaluate('''async () => {
                const nonce = await (await fetch('/wp-admin/admin-ajax.php?action=rest-nonce')).text();
                const response = await fetch('/index.php?rest_route=/wp/v2/posts', {
                    method:'POST', headers:{'Content-Type':'application/json','X-WP-Nonce':nonce},
                    body:JSON.stringify({title:'Written after fresh-machine recovery',
                        slug:'after-recovery',content:'Fresh-machine authenticated write succeeded.',status:'publish'})});
                const body=await response.json(); return {status:response.status,id:body.id};
            }''')
            if result.get("status") != 201 or not isinstance(result.get("id"), int):
                raise RuntimeError("Authenticated post-restore write failed")
        page.goto(ORIGIN + "/wp-admin/edit.php")
        page.get_by_role("link", name="Protected recovery record", exact=True).wait_for()
        page.screenshot(path=f"dist/{filename}", full_page=True)
        browser.close()
        return result


def stop_writers():
    require_job_swarm()
    docker("service", "scale", "--detach", "awka-wp_wp=0", "mysql-stack_db=0")
    wait("stopped volume writers", lambda: all(not docker("ps", "-q", "--filter", "volume=" + v) for v in VOLUMES), 180)


def start_writers():
    docker("service", "scale", "--detach", "mysql-stack_db=1", "awka-wp_wp=1")
    wait("MySQL restart", mysql_ready, 240)
    check("awka-wp", "/wp-login.php", b"user_login")


def source():
    prepare()
    TRANSFER.mkdir(mode=0o700)
    identity = bootstrap("source")
    for volume in VOLUMES:
        docker("volume", "create", volume)
    credentials = {name: secrets.token_hex(24) for name in ("mysql", "wordpress_db", "admin")}
    database(credentials, initialize=True)
    marker = "protected-" + secrets.token_hex(12)
    upload = "Uploaded application file: " + marker + "\n"
    seeded = wordpress("install", password=credentials["admin"], title="Protected recovery record",
                       slug="protected-recovery", content=marker, upload=upload)
    check("awka-wp", f"/?p={seeded['post_id']}", marker.encode())
    upload_path = urlsplit(seeded["upload_url"]).path
    code, content = probe("awka-wp", upload_path)
    if code != 200 or content != upload.encode():
        raise RuntimeError("Source upload does not match")
    stop_writers()
    checkpoint = utc()
    run("scripts/volume-backup.sh", "default", str(BUNDLE), *VOLUMES)
    protected = {"commit": os.environ["GITHUB_SHA"], "run_id": os.environ["GITHUB_RUN_ID"],
                 "source": identity, "checkpoint_at": checkpoint, "marker": marker, **seeded,
                 "upload_path": upload_path, "upload_sha256": hashlib.sha256(upload.encode()).hexdigest()}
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
    lost = wordpress("post", title="Written after backup - expected loss", slug="unprotected-after-backup",
                     content="This record is deliberately outside the recovery point.")
    check("awka-wp", f"/?p={lost['post_id']}", b"deliberately outside")
    browser_proof(credentials, "source-wordpress.png")
    incident = utc()
    stop_writers()
    docker("service", "scale", "--detach", "traefik_RP=0", "mysql-stack_phpmyadmin=0")
    for volume in VOLUMES:
        # Swarm retains stopped task containers; they still hold volume refs.
        # Remove only this drill's stopped application/database tasks, never force.
        for cid in docker("ps", "-aq", "--filter", "volume=" + volume).split():
            info = json.loads(docker("inspect", cid))[0]
            owner = info["Config"]["Labels"].get("com.docker.swarm.service.name")
            if info["State"]["Running"] or owner not in {"awka-wp_wp", "mysql-stack_db"}:
                raise RuntimeError("Refusing to remove a container outside the stopped drill workloads")
            result = subprocess.run(["docker", "rm", cid], capture_output=True)
            if result.returncode and subprocess.run(["docker", "inspect", cid], capture_output=True).returncode == 0:
                raise RuntimeError("Stopped drill container could not be removed")
        docker("volume", "rm", volume)
    wait("source endpoint unavailable", lambda: probe("awka-wp")[0] == 0)
    result = {**protected, "incident_at": incident, "snapshot": snapshot["id"],
              "bundle_path": str(BUNDLE), "post_backup_record": lost, "source_volumes_removed": True,
              "scope": "Synthetic WordPress/MySQL state; two source volumes deleted before transfer"}
    save(TRANSFER / "source.json", result)
    save(Path("dist/fresh-source.json"), result)
    print("PASS source post, upload and original login verified", flush=True)
    print("PASS encrypted checkpoint created; one later record intentionally excluded", flush=True)
    print("PASS source application volumes removed and source endpoint unavailable", flush=True)


def restore():
    started = time.monotonic()
    prepare()
    source_report = json.loads((TRANSFER / "source.json").read_text())
    if source_report["commit"] != os.environ["GITHUB_SHA"] or source_report["run_id"] != os.environ["GITHUB_RUN_ID"]:
        raise RuntimeError("Recovery artifact belongs to a different workflow execution")
    if not source_report["source_volumes_removed"] or machine()["machine_id_sha256"] == source_report["source"]["machine_id_sha256"]:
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
    check("awka-wp", f"/?p={protected['post_id']}", protected["marker"].encode())
    code, upload = probe("awka-wp", protected["upload_path"])
    if code != 200 or hashlib.sha256(upload).hexdigest() != protected["upload_sha256"]:
        raise RuntimeError("Restored upload differs")
    if wordpress("inspect", slug="unprotected-after-backup")["exists"]:
        raise RuntimeError("The post-backup record unexpectedly survived")
    new_post = browser_proof(credentials, "restored-wordpress.png", create=True)
    check("awka-wp", f"/?p={new_post['id']}", b"authenticated write succeeded")
    stop_writers()
    start_writers()
    check("awka-wp", f"/?p={new_post['id']}", b"authenticated write succeeded")
    check("awka-wp", f"/?p={protected['post_id']}", protected["marker"].encode())
    code, upload = probe("awka-wp", protected["upload_path"])
    if code != 200 or hashlib.sha256(upload).hexdigest() != protected["upload_sha256"]:
        raise RuntimeError("Uploaded file did not survive the post-restore restart")
    verified_at = utc()
    rto = (datetime.fromisoformat(verified_at) - datetime.fromisoformat(source_report["incident_at"])).total_seconds()
    rpo = (datetime.fromisoformat(source_report["incident_at"]) - datetime.fromisoformat(protected["checkpoint_at"])).total_seconds()
    budgets = {"rto_seconds": int(os.environ.get("DR_RTO_BUDGET_SECONDS", "900")),
               "rpo_seconds": int(os.environ.get("DR_RPO_BUDGET_SECONDS", "300"))}
    if not (0 < rto <= budgets["rto_seconds"] and 0 < rpo <= budgets["rpo_seconds"]):
        raise RuntimeError(f"Lab recovery budget exceeded: RTO {rto:.3f}s, checkpoint age {rpo:.3f}s")
    result = {"commit": os.environ["GITHUB_SHA"], "run_id": os.environ["GITHUB_RUN_ID"],
              "source": protected["source"], "destination": identity,
              "checkpoint_at": protected["checkpoint_at"], "incident_at": source_report["incident_at"],
              "verified_at": verified_at, "rto_seconds": round(rto, 3),
              "observed_rpo_window_seconds": round(rpo, 3), "lab_budgets": budgets,
              "destination_execution_seconds": round(time.monotonic() - started, 3),
              "lost_post_backup_records": 1, "restored_upload_sha256": protected["upload_sha256"],
              "original_login_verified": True, "authenticated_write_http": new_post["status"],
              "post_restore_restart_verified": True, "existing_volume_overwrite_refused": True,
              "source_volumes_removed": True, "restored_volumes": list(VOLUMES),
              "scope": "WordPress/MySQL on a separate hosted VM; synthetic state and local TLS"}
    save(Path("dist/fresh-restore.json"), result)
    print("PASS independent machine and new Swarm identity", flush=True)
    print("PASS original post, uploaded-file hash and administrator login", flush=True)
    print("PASS authenticated HTTP 201 write persisted after database/application restart", flush=True)
    print("PASS one post-backup record lost, matching the defined recovery point", flush=True)
    print("PASS existing-volume overwrite refused", flush=True)
    print(f"RTO {rto:.3f}s; observed recovery-point window {rpo:.3f}s", flush=True)
    print("RTO includes source loss, artifact transfer, runner queue, restore and application checks", flush=True)
    print("Scope: WordPress/MySQL only; lab budgets are not production guarantees", flush=True)


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("source", "restore"):
        raise SystemExit("Usage: fresh-restore.py source|restore")
    {"source": source, "restore": restore}[sys.argv[1]]()
