#!/usr/bin/env python3
"""Build a reproducible source release from selected project files."""

import hashlib
import io
import json
import re
import subprocess
import sys
import tarfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIRS = {
    "cleanup", "docs", "glpi", "jenkins", "mongo", "mysql-dev",
    "mysql-stack", "passbolt", "portainer", "runbooks", "scripts",
    "superset", "traefik", "wordpress-apps", "policy", "monitoring",
}
SOURCE_NAMES = {"edge-networks.txt", "README", "README.md", "dockerfile", "Dockerfile", "sample.env", ".dockerignore", "SHA256SUMS", "FRESH_RESTORE_SHA256SUMS", "SERVICE_GALLERY_SHA256SUMS", "requirements.txt", "requirements.in", "overrides.in"}
SOURCE_SUFFIXES = {".md", ".yml", ".yaml", ".sh", ".py", ".ini", ".mmd", ".cfg", ".rego", ".alloy", ".json"}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def selected_files():
    paths = []
    for raw in git("ls-tree", "-rz", "--name-only", "HEAD").split(b"\0"):
        if not raw:
            continue
        path = Path(raw.decode())
        if path in {Path(".github/workflows/release.yml"), Path(".github/workflows/catalog-scan.yml"), Path(".github/workflows/disaster-recovery.yml"), Path(".github/workflows/glpi-recovery.yml"), Path(".github/workflows/service-gallery.yml"), Path(".github/dependabot.yml"), Path(".gitleaksignore"), Path(".gitignore"), Path(".gitattributes")}:
            paths.append(path)
            continue
        if path.parts[:2] == ("docs", "evidence") and path.suffix in {".png", ".log", ".txt"}:
            pass
        elif path.name == ".env.example" or path == Path("README.md"):
            pass
        elif path.parts[0] not in SOURCE_DIRS:
            continue
        elif path.name not in SOURCE_NAMES and path.suffix not in SOURCE_SUFFIXES:
            continue
        if any(part.startswith(".") for part in path.parts) and path.name not in {".env.example", ".dockerignore"}:
            continue
        paths.append(path)
    return sorted(paths, key=str)


def add_bytes(archive, name, data, timestamp):
    info = tarfile.TarInfo(name)
    info.size = len(data)
    info.mode = 0o755 if name.endswith(".sh") else 0o644
    info.mtime = timestamp
    info.uid = info.gid = 0
    info.uname = info.gname = ""
    archive.addfile(info, io.BytesIO(data))


def main():
    if len(sys.argv) != 2 or not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", sys.argv[1]):
        raise SystemExit("Usage: python3 scripts/package_release.py vMAJOR.MINOR.PATCH")
    version = sys.argv[1]
    prefix = f"traefik-swarm-infra-{version}"
    output = ROOT / "dist"
    output.mkdir(exist_ok=True)
    archive_path = output / f"{prefix}.tar.gz"
    timestamp = int(git("show", "-s", "--format=%ct", "HEAD").strip())
    entries = []
    # GNU gzip -n omits the original name and time. Use a fixed compression
    # level so Python's changing gzip defaults cannot change the archive.
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode="w", format=tarfile.USTAR_FORMAT) as archive:
        for path in selected_files():
            data = git("show", f"HEAD:{path.as_posix()}")
            add_bytes(archive, f"{prefix}/{path.as_posix()}", data, timestamp)
            entries.append({"path": path.as_posix(), "sha256": hashlib.sha256(data).hexdigest()})
        manifest = {"version": version, "commit": git("rev-parse", "HEAD").decode().strip(), "files": entries}
        add_bytes(archive, f"{prefix}/MANIFEST.json", (json.dumps(manifest, indent=2) + "\n").encode(), timestamp)
    archive_path.write_bytes(subprocess.check_output(["gzip", "-n", "-9"], input=stream.getvalue()))
    digest = hashlib.sha256(archive_path.read_bytes()).hexdigest()
    (output / "SHA256SUMS").write_text(f"{digest}  {archive_path.name}\n")
    print(f"Created {archive_path} ({len(entries)} source files)")
    print(f"SHA-256: {digest}")


if __name__ == "__main__":
    main()
