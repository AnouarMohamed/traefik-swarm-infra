"""Capture stopped catalog volumes and verify encrypted backup recovery in CI."""
import hashlib
import json
import os
import secrets
import subprocess
import time
from pathlib import Path
from lab import docker, require_job_swarm, wait, TEMP


def run(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def main():
    require_job_swarm()
    for service in json.loads(docker("service", "inspect", *docker("service", "ls", "-q").split())):
        spec = service["Spec"]
        if "Replicated" in spec["Mode"]:
            docker("service", "scale", "--detach", spec["Name"] + "=0")
    volumes = sorted(docker("volume", "ls", "-q").split())
    if not volumes:
        raise RuntimeError("No catalog state to protect")
    wait("all volume writers stopped", lambda: all(not docker("ps", "-q", "--filter", "volume="+v) for v in volumes), 180)
    base = TEMP / "volume-recovery"
    base.mkdir(mode=0o700)
    password = base / "restic-password"
    password.write_text(secrets.token_hex(32))
    password.chmod(0o600)
    os.environ.update(RESTIC_REPOSITORY=str(base / "encrypted-repository"), RESTIC_PASSWORD_FILE=str(password),
        BACKUP_HELPER_IMAGE="wordpress:7.2.0-php8.4-apache@sha256:00612fa4596cd40e43a7f193c72286bb78019f175f37c00d7ed41be40c0454f3")
    bundle = base / "bundle"
    start = time.monotonic()
    run("scripts/volume-backup.sh", "default", str(bundle), *volumes)
    run("restic", "init", stdout=subprocess.DEVNULL)
    run("scripts/backup-store.sh", str(bundle), stdout=subprocess.DEVNULL)
    snapshots = json.loads(subprocess.check_output(["restic", "snapshots", "--json"]))
    snapshot, = snapshots
    target = base / "restored"
    run("scripts/backup-restore.sh", snapshot["id"], str(target), stdout=subprocess.DEVNULL)
    restored = target / bundle.relative_to("/")
    run("sha256sum", "--check", "--strict", "SHA256SUMS", cwd=restored)
    for archive in bundle.glob("*.tar"):
        with archive.open("rb") as a, (restored/archive.name).open("rb") as b:
            if hashlib.file_digest(a,"sha256").digest()!=hashlib.file_digest(b,"sha256").digest():
                raise RuntimeError("Restored archive differs")
    result = {"commit":os.environ["GITHUB_SHA"], "volumes":volumes, "archives":len(volumes),
        "elapsed_seconds":round(time.monotonic()-start,3), "snapshot":snapshot["id"],
        "encrypted_restore_match":True, "scope":"cold volume archives restored to a fresh directory on the CI host"}
    Path("dist/volume-recovery.json").write_text(json.dumps(result,indent=2)+"\n")
    print("PASS encrypted recovery of",len(volumes),"catalog volumes with every archive matching",flush=True)

if __name__ == "__main__":
    main()
