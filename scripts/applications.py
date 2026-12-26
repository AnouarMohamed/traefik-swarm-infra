"""Deploy the catalog only on the fresh manager initialized in this GitHub job."""

import base64
import json
import os
import re
import secrets
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from playwright.sync_api import sync_playwright

from capture import capture_edge, launch_chrome
from lab import TEMP, HTTPS_PORT, docker, require_job_swarm, service_container, wait

OUTPUT = Path("dist")
SITES = sorted(Path("wordpress-apps").glob("*/*.stack.yml"))
SERVICES = {
    "mysql-stack": "mysql-stack/mysql-stack.yml",
    "mysql-dev": "mysql-dev/mysql-dev-stack.yml",
    "superset-stack": "superset/superset-stack.yml",
    "portainer": "portainer/portainer-agent-stack.yml",
    "mongo": "mongo/mongo.stack.yml",
    "passbolt": "passbolt/passbolt.stack.yml",
    "jenkins-stack": "jenkins/jenkins-stack.yml",
    "glpi": "glpi/glpi.stack.yml",
}
REPORT = {"routes": {}, "sites": {}, "https_port": HTTPS_PORT}
CLIENT_NAMESPACE = False


def secret(name, value=None):
    value = value or secrets.token_hex(32)
    docker("secret", "create", name, "-", data=value.encode())
    return value


def deploy(name, source, env=None):
    # Preserve services, volumes, secrets, middleware and ports. Only change the
    # public domain and remove ACME from temporary copies for this lab.
    folder = TEMP / "stacks" / name
    folder.mkdir(parents=True, exist_ok=True)
    content = Path(source).read_text().replace("${BASE_DOMAIN:?set BASE_DOMAIN}", "swarm.test")
    content = re.sub(r"^.*\.tls\.certresolver=.*$", "", content, flags=re.M)
    if ".swarm.test" not in content or "itorchestra.com" in content:
        raise RuntimeError(f"Unexpected domain in {source}")
    stack = folder / "stack.yml"
    stack.write_text(content)
    if env:
        (folder / ".env").write_text(env)
    docker("stack", "deploy", "--resolve-image", "never", "--detach=true", "-c", str(stack), name)


def probe(host, path="/", auth=None, source=None):
    # curl verifies the DNS subject on the ephemeral certificate and connects
    # only to the local edge. No redirect is followed and no password is logged.
    fqdn = f"{host}.swarm.test" if host else "127.0.0.1"
    headers = b""
    if auth:
        headers = b"Authorization: Basic " + base64.b64encode(auth.encode()) + b"\n"
    result = subprocess.run(
        (["sudo", "ip", "netns", "exec", "proof-client"] if CLIENT_NAMESPACE else []) +
        ["curl", *(["--interface", source] if source else []), "--silent", "--max-time", "5", "--noproxy", "*", "--header", "@-",
         "--write-out", "\n%{http_code}", "--cacert", str(TEMP / "lab-ca.crt"),
         "--resolve", f"{fqdn}:{HTTPS_PORT}:{'198.18.0.1' if CLIENT_NAMESPACE else '127.0.0.1'}", f"https://{fqdn}:{HTTPS_PORT}{path}"],
        input=headers, capture_output=True, timeout=8)
    if result.returncode:
        return 0, b""
    body, _, code = result.stdout.rpartition(b"\n")
    return int(code), body


def check(host, path, marker, auth=None, timeout=180):
    last = 0

    def available():
        nonlocal last
        last, body = probe(host, path, auth)
        return last == 200 and marker.lower() in body.lower()

    try:
        wait(f"Backend {host}{path}", available, timeout)
    except TimeoutError as error:
        raise RuntimeError(f"{host} last returned HTTP {last}, expected 200 and {marker!r}") from error
    public = probe(host, path)[0] if auth else last
    if auth and public != 401:
        raise RuntimeError(f"{host} allowed an unauthenticated request ({public})")
    REPORT["routes"][f"{host}.swarm.test"] = {
        "path": path, "anonymous": public, "verified": last,
        "body_contains": marker.decode(), "tls": True,
    }
    print(f"PASS  {host}.swarm.test{path}  anonymous={public}  verified={last}", flush=True)


def mysql_ready():
    cid = service_container("mysql-stack_db")
    if cid and docker("inspect", "--format", "{{.State.Health.Status}}", cid) == "healthy":
        return cid
    return None


def sites(admin):
    cid = wait("MySQL health", mysql_ready, 240)
    schemas = []
    for site in SITES:
        name = site.parent.name
        sample = (site.parent / "sample.env").read_text()
        settings = dict(line.split("=", 1) for line in sample.splitlines() if line)
        user = settings["WORDPRESS_DB_USER"]
        if (not re.fullmatch("[a-z][a-z0-9]{0,30}", user) or user in schemas
                or settings != {"WORDPRESS_DB_HOST": "mysql-stack_db", "WORDPRESS_DB_USER": user,
                                "WORDPRESS_DB_NAME": user}):
            raise ValueError(f"Review the database sample for {name} before using it in the lab")
        schemas.append(user)
        password = secret(f"{name}-db-password")
        docker("volume", "create", name)
        sql = (f"CREATE DATABASE {user}; CREATE USER '{user}'@'%' IDENTIFIED BY '{password}'; "
               f"GRANT ALL ON {user}.* TO '{user}'@'%';")
        docker("exec", "-i", cid, "sh", "-ec",
               'MYSQL_PWD="$(cat /run/secrets/MYSQL_PRIME_ROOT_PASSWORD)" exec mysql -uroot',
               data=sql.encode())
        deploy(name, site, sample)

    endpoints = {}
    for site in SITES:
        name = site.parent.name
        task = wait("WordPress task", lambda: service_container(name + "_wp"))
        info = json.loads(docker("inspect", task))[0]
        endpoints[name] = info["NetworkSettings"]["Networks"]["edge-" + name]["IPAddress"]
    denied_connections = 0
    for site in SITES:
        name = site.parent.name
        task = service_container(name + "_wp")
        peers = [ip for other, ip in endpoints.items() if other != name]
        isolation = "foreach(array_slice($argv,1) as $ip) { $s=@fsockopen($ip,8080,$errno,$errstr,0.5); if($s) {fclose($s); exit(1);} }"
        docker("exec", task, "php", "-r", isolation, *peers)
        denied_connections += len(peers)
    if denied_connections != 30:
        raise RuntimeError("Unexpected number of isolation checks")
    REPORT["network_denials"] = denied_connections
    print(f"PASS  {denied_connections} direct cross-site backend connections blocked", flush=True)

    for index, site in enumerate(SITES):
        name = site.parent.name
        protected = bool(re.search(r"middlewares=[^\n]*\bauthinfra\b", site.read_text()))
        check(name, "/wp-admin/install.php?step=1", b"weblog_title", admin if protected else None)
        wp = wait("WordPress task", lambda: service_container(name + "_wp"))
        others = [schema for schema in schemas if schema != schemas[index]]
        test = """mysqli_report(MYSQLI_REPORT_OFF);
$db = new mysqli(getenv("WORDPRESS_DB_HOST"), getenv("WORDPRESS_DB_USER"),
    trim(file_get_contents(getenv("WORDPRESS_DB_PASSWORD_FILE"))), getenv("WORDPRESS_DB_NAME"));
if ($db->connect_error || !$db->query("SELECT 1")) exit(1);
foreach (array_slice($argv, 1) as $other) {
    if ($db->select_db($other) || $db->errno !== 1044) exit(2);
}"""
        docker("exec", wp, "php", "-r", test, *others)
        REPORT["sites"][name] = {"own_database": "ok", "denied_schemas": others, "mysql_error": 1044}
        print(f"PASS  {name} own database OK, denied on {len(others)} other schemas (MySQL 1044)", flush=True)

def verify_catalog(admin):
    status, body = probe("", "/api/http/routers", admin)
    if status != 200:
        raise RuntimeError(f"Traefik API returned {status}")
    routes = [r for r in json.loads(body) if r["provider"] == "swarm"]
    enabled = {r["rule"] for r in routes if r["status"] == "enabled" and "websecure" in r["entryPoints"]}
    expected = {"Host(`" + host + "`)" for host in REPORT["routes"]} | {"Host(`127.0.0.1`)"}
    if enabled != expected:
        raise RuntimeError(f"Unexpected HTTPS router set: {enabled ^ expected}")
    rows = docker("service", "ls", "--format", "{{.Name}} {{.Replicas}}").splitlines()
    services = dict(row.split() for row in rows)
    stacks = docker("stack", "ls", "--format", "{{.Name}}").splitlines()
    specifications = json.loads(docker("service", "inspect", *services))
    limits = {}
    for service in specifications:
        spec = service["Spec"]
        configured = spec["TaskTemplate"].get("Resources", {}).get("Limits", {})
        if configured.get("NanoCPUs", 0) <= 0 or configured.get("MemoryBytes", 0) <= 0:
            raise RuntimeError("Running service lacks resource limits: " + spec["Name"])
        limits[spec["Name"]] = configured
    REPORT["resource_limits"] = limits
    print(f"PASS  {len(limits)} running services enforce CPU and memory limits", flush=True)
    templates = set(Path().glob("*/*stack.yml")) | set(SITES)
    tested = {Path(path) for path in SERVICES.values()} | set(SITES) | {Path("traefik/traefik.stack.yml")}
    if templates != tested or len(stacks) != len(templates) or any(n != "1/1" for n in services.values()):
        raise RuntimeError(f"Catalog coverage failed: {templates ^ tested} / {stacks} / {services}")
    images = {}
    for kind in ["edge", "wordpress", "superset"]:
        image = f"ito/{kind}:ci"
        image_id = docker("image", "inspect", image, "--format", "{{.Id}}")
        tasks = docker("ps", "-q", "--filter", "ancestor=" + image).splitlines()
        expected_count = len(SITES) if kind == "wordpress" else 1
        if len(tasks) != expected_count:
            raise RuntimeError(f"Expected {expected_count} running {kind} tasks, found {len(tasks)}")
        if any(docker("inspect", "--format", "{{.Image}}", task) != image_id for task in tasks):
            raise RuntimeError(f"Running task differs from the tested {kind} image")
        images[kind] = image_id
    REPORT.update(image_ids=images, services=services, stacks=sorted(stacks), https_routers=sorted(enabled),
                  utc=datetime.now(timezone.utc).isoformat(), commit=os.environ["GITHUB_SHA"])
    blocked = sum(len(site["denied_schemas"]) for site in REPORT["sites"].values())
    print(f"PASS  {blocked} cross-site schema selections denied", flush=True)
    print(f"PASS  {len(stacks)} stacks, {len(services)} services, {len(enabled)} HTTPS routers", flush=True)
    (OUTPUT / "applications.json").write_text(json.dumps(REPORT, indent=2) + "\n")
    with sync_playwright() as tool:
        browser = launch_chrome(tool)
        capture_edge(browser, catalog=True)
        browser.close()


def main():
    require_job_swarm()
    admin = "probe:" + (TEMP / "dashboard-pass").read_text().strip()
    os.environ.update(WORDPRESS_IMAGE="ito/wordpress:ci", SUPERSET_IMAGE="ito/superset:ci",
                      MONGO_ROOT_SECRET="MONGO_ROOT_PASSWORD", MONGO_ADMIN_CIDRS="192.0.2.1/32", PORTAINER_ADMIN_CIDRS="192.0.2.1/32")
    node = docker("info", "--format", "{{.Swarm.NodeID}}")
    docker("node", "update", "--label-add", "portainer_agent=true", node)
    for name in ["mysql-net", "mysql-dev", "mongo-db", "db-glpi", "db-superset"] + ["db-" + p.parent.name for p in SITES]:
        docker("network", "create", "--driver", "overlay", "--internal", name)
    for name in ["mysql-vol", "mysql-dev", "mongo-db", "mongo-config", "jenkins-home", "superset-vol"]:
        docker("volume", "create", name)
    for name in ["MYSQL_PRIME_ROOT_PASSWORD", "MYSQL_DEV_ROOT_PASSWORD", "superset-key-v1",
                 "PASSBOLT_ROOT_PASSWORD", "PASSBOLT_DB_PASSWORD", "MONGO_ROOT_PASSWORD",
                 "MONGO_EXPRESS_SESSION", "MONGO_EXPRESS_COOKIE"]:
        secret(name)
    secret("PASSBOLT_DB_USER", "passlab")
    secret("PASSBOLT_DB_DATABASE", "passlab")
    mongo = "admin:" + secret("MONGO_EXPRESS_PASSWORD")
    for name, path in SERVICES.items():
        deploy(name, path)

    sites(admin)
    global CLIENT_NAMESPACE
    commands = [
        ["netns", "add", "proof-client"],
        ["link", "add", "proof-host", "type", "veth", "peer", "name", "proof-peer"],
        ["link", "set", "proof-peer", "netns", "proof-client"],
        ["addr", "add", "198.18.0.1/24", "dev", "proof-host"],
        ["link", "set", "proof-host", "up"],
        ["-n", "proof-client", "addr", "add", "198.18.0.2/24", "dev", "proof-peer"],
        ["-n", "proof-client", "addr", "add", "198.18.0.3/24", "dev", "proof-peer"],
        ["-n", "proof-client", "link", "set", "proof-peer", "up"],
        ["-n", "proof-client", "link", "set", "lo", "up"],
    ]
    for command in commands:
        subprocess.run(["sudo", "ip", *command], check=True)
    CLIENT_NAMESPACE = True
    for host in ["por", "mongo-panel"]:
        wait(f"{host} denies out-of-range clients", lambda: probe(host)[0] == 403, 180)
        print(f"PASS  {host}.swarm.test  403 outside administrator CIDR", flush=True)

    # Host publication preserves the loopback source without trusting the mesh.
    allowed = "198.18.0.2/32"
    os.environ.update(MONGO_ADMIN_CIDRS=allowed, PORTAINER_ADMIN_CIDRS=allowed)
    for name in ["portainer", "mongo"]:
        deploy(name, SERVICES[name])

    check("por", "/api/status", b"version")
    for host in ["por", "mongo-panel"]:
        denied = probe(host, source="198.18.0.3")[0]
        if denied != 403:
            raise RuntimeError(f"{host}: second source was accepted ({denied})")
        print(f"PASS  {host} source 198.18.0.3 denied while 198.18.0.2 is allowed", flush=True)
    REPORT["source_isolation"] = {"allowed": "198.18.0.2", "denied": "198.18.0.3", "denied_http": 403}
    check("mongo-panel", "/", b"Mongo Express", mongo)
    CLIENT_NAMESPACE = False
    check("pip", "/login", b"jenkins", admin)
    check("admin", "/", b"phpmyadmin", admin)
    check("dev", "/", b"phpmyadmin", admin)
    check("bi", "/login/", b"superset")
    check("passvault", "/healthcheck/status.json", b"success")
    check("glpi", "/", b"glpi")
    REPORT["denied_before_allowlist_change"] = {"por": 403, "mongo-panel": 403}
    verify_catalog(admin)


if __name__ == "__main__":
    main()
