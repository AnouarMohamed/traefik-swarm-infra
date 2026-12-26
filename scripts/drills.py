#!/usr/bin/env python3
"""Break and restore disposable Swarm resources. Only the hosted smoke job may run this."""

import base64
import gzip
import hashlib
import json
import os
import secrets
import ssl
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from lab import TEMP, HTTPS_ORIGIN, docker, require_job_swarm, service_container, wait

EDGE = "traefik_RP"
APP = "rollback-probe"
DASHBOARD = HTTPS_ORIGIN + "/dashboard/"
TLS = ssl.create_default_context(cafile=str(TEMP / "lab-ca.crt"))
RESULTS = {}


def response(password=None):
    headers = {}
    if password is not None:
        token = base64.b64encode(f"probe:{password}".encode()).decode()
        headers["Authorization"] = "Basic " + token
        url = DASHBOARD
    else:
        headers["Host"] = "rollback.invalid"
        url = HTTPS_ORIGIN + "/"
    try:
        with urlopen(Request(url, headers=headers), context=TLS, timeout=2) as result:
            return result.status, result.read()
    except HTTPError as error:
        return error.code, b""
    except (URLError, TimeoutError, ConnectionError):
        return 0, b""


def record(name, start, **evidence):
    elapsed = round(time.monotonic() - start, 3)
    RESULTS[name] = {"elapsed_seconds": elapsed, **evidence}
    print(f"PASS  {name}  {elapsed:.3f}s  {evidence}", flush=True)


def recover_edge(password):
    old = service_container(EDGE)
    if not old or response(password)[0] != 200:
        raise RuntimeError("edge baseline failed")
    start = time.monotonic()
    docker("kill", old)
    failed = response(password)[0]
    if failed == 200:
        raise RuntimeError("did not observe a failed request")
    def replacement():
        new = service_container(EDGE)
        return new if new and new != old and response(password)[0] == 200 else None
    new = wait("automatic edge replacement", replacement)
    record("edge_replacement", start, previous=old, replacement=new, first_probe=failed, final_http=200)


def rotate(password):
    fresh = secrets.token_urlsafe(32)
    htpasswd = subprocess.check_output(["htpasswd", "-niB", "probe"], input=(fresh + "\n").encode())
    start = time.monotonic()
    docker("secret", "create", "traefik-users-v2", "-", data=htpasswd)
    docker("service", "update", "--detach", "--secret-rm", "traefik-users-v1",
           "--secret-add", "source=traefik-users-v2,target=dashboard-users,uid=65532,mode=0400", EDGE)
    wait("new dashboard credential", lambda: response(fresh)[0] == 200)
    old_code = response(password)[0]
    if old_code != 401:
        raise RuntimeError("the old credential was not rejected")
    record("secret_rotation", start, old_http=old_code, new_http=200, version="traefik-users-v2")


def update_state():
    # Swarm may not populate UpdateStatus immediately after a detached update.
    # An empty state is pending; keep polling instead of failing the template.
    return docker("service", "inspect", APP, "--format", "{{with .UpdateStatus}}{{.State}}{{end}}")


def rollback():
    docker("service", "create", "--detach", "--name", APP, "--network", "traefik-net",
           "--restart-delay", "1s", "--update-monitor", "15s", "--update-failure-action", "pause",
           "--label", "traefik.enable=true",
           "--label", "traefik.http.routers.proof.rule=Host(`rollback.invalid`)",
           "--label", "traefik.http.routers.proof.tls=true",
           "--label", "traefik.http.routers.proof.entrypoints=websecure",
           "--label", "traefik.http.services.proof.loadbalancer.server.port=80",
           "traefik/whoami:v1.11.0@sha256:200689790a0a0ea48ca45992e0450bc26ccab5307375b41c84dfc4f2475937ab", "--name=known-good")
    def ready():
        code, body = response()
        return code == 200 and b"known-good" in body
    wait("known-good app route", ready)
    start = time.monotonic()
    docker("service", "update", "--detach", "--args=--invalid-demo-option", APP)
    wait("paused bad rollout", lambda: update_state() == "paused")
    outage = response()[0]
    if outage == 200:
        raise RuntimeError("expected the deliberately broken service to be unavailable")
    rollback_start = time.monotonic()
    docker("service", "rollback", "--detach", APP)
    wait("restored application response", ready)
    restored = round(time.monotonic() - rollback_start, 3)
    wait("Swarm rollback confirmation", lambda: update_state() == "rollback_completed")
    record("app_rollback", start, failure_http=outage, restored_http=200, rollback_to_http_seconds=restored,
           state=update_state())


def database():
    image = "mysql:8.4.13.1@sha256:2eefa37102820b382a2655dd5f0d3c237dc9e7101881cf8606f0552b134676ac"
    password = secrets.token_hex(32)
    docker("secret", "create", "drill-password", "-", data=password.encode())
    client = f"[client]\nuser=root\npassword={password}\n".encode()
    docker("secret", "create", "backup-client", "-", data=client)
    docker("network", "create", "--driver", "overlay", "--internal", "drill-private")
    for name in ("source", "restored"):
        docker("service", "create", "--detach", "--name", f"db-{name}", "--network", "drill-private",
               "--secret", "drill-password", "--secret", "backup-client",
               "--mount", f"type=volume,src=drill-{name},dst=/var/lib/mysql",
               "--env", "MYSQL_ROOT_PASSWORD_FILE=/run/secrets/drill-password", image)
    def ready(service):
        cid = service_container(service)
        if cid:
            try:
                if sql(cid, "SELECT 1;") == "1":
                    return cid
            except RuntimeError:
                pass
        return None

    def sql(cid, statement):
        return docker("exec", "-i", cid, "mysql", "--defaults-extra-file=/run/secrets/backup-client",
                      "--protocol=tcp", "--host=127.0.0.1", "--batch", "--skip-column-names",
                      data=statement.encode())

    source = wait("first database", lambda: ready("db-source"), 180)
    dest = wait("fresh database", lambda: ready("db-restored"), 180)
    seed = secrets.token_hex(8)
    sql(source, f"""CREATE DATABASE proof;
        CREATE TABLE proof.events (id INT PRIMARY KEY, payload CHAR(64) NOT NULL);
        INSERT INTO proof.events WITH RECURSIVE ids AS
        (SELECT 1 AS n UNION ALL SELECT n+1 FROM ids WHERE n<500)
        SELECT n,SHA2(CONCAT('{seed}',n),256) FROM ids;""")
    query = "SELECT id,payload FROM proof.events ORDER BY id;"
    rows = sql(source, query)
    if len(rows.splitlines()) != 500 or sql(dest, "SHOW DATABASES LIKE 'proof';"):
        raise RuntimeError("source or restore destination has unexpected data")
    backup = TEMP / "mysql-backup"
    subprocess.run(["scripts/mysql-backup.sh", "default", "db-source", "proof", str(backup)],
                   check=True, timeout=90)
    subprocess.run(["sha256sum", "--check", "SHA256SUMS"], cwd=backup, check=True)
    archive = backup / "proof.sql.gz"
    if not archive.stat().st_size or source == dest:
        raise RuntimeError("invalid backup or duplicate container")
    start = time.monotonic()
    with gzip.open(archive, "rt") as stream:
        sql(dest, stream.read())
    restored = sql(dest, query)
    if rows != restored:
        raise RuntimeError("restored rows differ")
    record("mysql_restore", start, source=source, target=dest, rows=500, archive_bytes=archive.stat().st_size,
           sha256=hashlib.sha256(restored.encode()).hexdigest(), match=True)


def main():
    require_job_swarm()
    password = (TEMP / "dashboard-pass").read_text().strip()
    recover_edge(password)
    rotate(password)
    rollback()
    database()
    report = {"commit": os.environ["GITHUB_SHA"], "utc": datetime.now(timezone.utc).isoformat(), "tests": RESULTS}
    Path("dist/recovery.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
