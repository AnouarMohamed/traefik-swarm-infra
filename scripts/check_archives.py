"""Inspect authenticated source and Docker archives without extracting files or using a daemon."""

import gzip
import hashlib
import json
import re
import sys
import tarfile
from pathlib import Path

SOURCE = "https://github.com/AnouarMohamed/traefik-swarm-infra"
USERS = {"edge": "65532:65532", "wordpress": "www-data", "superset": "superset"}


def digest(stream):
    hasher = hashlib.sha256()
    while block := stream.read(1024 * 1024):
        hasher.update(block)
    return hasher.hexdigest()


def check_source(version):
    prefix = f"traefik-swarm-infra-{version}"
    files = {}
    manifest = None
    with tarfile.open(prefix + ".tar.gz", "r|gz") as archive:
        for member in archive:
            path = member.name.removeprefix(prefix + "/")
            if not member.isfile() or path == member.name or Path(path).is_absolute() or ".." in Path(path).parts:
                raise ValueError(f"Unexpected source entry {member.name}")
            if path in files or (path == "MANIFEST.json" and manifest):
                raise ValueError(f"Duplicate source entry {path}")
            stream = archive.extractfile(member)
            if path == "MANIFEST.json":
                manifest = json.load(stream)
            else:
                files[path] = digest(stream)
    if not manifest or manifest["version"] != version or not re.fullmatch("[0-9a-f]{40}", manifest["commit"]):
        raise ValueError("Invalid release manifest")
    expected = {item["path"]: item["sha256"] for item in manifest["files"]}
    if files != expected or len(files) != len(manifest["files"]):
        raise ValueError("Source contents differ from MANIFEST.json")
    print(f"PASS  {len(files)} source files verified at {manifest['commit']}")
    return manifest["commit"]


def check_image(kind, commit):
    image_id = Path(f"{kind}.image-id.txt").read_text().strip()
    if not re.fullmatch("sha256:[0-9a-f]{64}", image_id):
        raise ValueError(f"Invalid {kind} image ID")
    config_name = "blobs/" + image_id.replace(":", "/")
    layers = {}
    config = manifest = None
    # Read the Docker save stream once. An OCI layer's diff ID covers the
    # uncompressed tar bytes, even when the saved blob is gzip-compressed.
    with tarfile.open(kind + ".tar.gz", "r|gz", bufsize=1024 * 1024) as archive:
        for member in archive:
            if not member.isfile():
                continue
            stream = archive.extractfile(member)
            if member.name == "manifest.json":
                manifest, = json.load(stream)
            elif member.name == config_name:
                data = stream.read()
                if "sha256:" + hashlib.sha256(data).hexdigest() != image_id:
                    raise ValueError(f"{kind} image configuration digest mismatch")
                config = json.loads(data)
            elif member.name.startswith("blobs/sha256/"):
                if stream.peek(2)[:2] == b"\x1f\x8b":
                    stream = gzip.GzipFile(fileobj=stream)
                layers[member.name] = "sha256:" + digest(stream)
    if not manifest or not config or manifest["Config"] != config_name or manifest["RepoTags"] != [f"ito/{kind}:ci"]:
        raise ValueError(f"Unexpected {kind} image manifest or tag")
    if [layers[name] for name in manifest["Layers"]] != config["rootfs"]["diff_ids"]:
        raise ValueError(f"{kind} image layer mismatch")
    runtime = config["config"]
    labels = runtime["Labels"]
    if (config["os"], config["architecture"], runtime["User"]) != ("linux", "amd64", USERS[kind]):
        raise ValueError(f"Unexpected {kind} runtime")
    if labels["org.opencontainers.image.revision"] != commit or labels["org.opencontainers.image.source"] != SOURCE:
        raise ValueError(f"{kind} was built from a different source")
    print(f"PASS  {kind}  {image_id}  {len(manifest['Layers'])} layers  user={runtime['User']}", flush=True)


if __name__ == "__main__":
    if len(sys.argv) != 2 or not re.fullmatch(r"v\d+\.\d+\.\d+", sys.argv[1]):
        raise SystemExit("Usage: python3 scripts/check_archives.py vMAJOR.MINOR.PATCH")
    revision = check_source(sys.argv[1])
    if tuple(map(int, sys.argv[1][1:].split("."))) >= (0, 5, 0):
        for image in USERS:
            check_image(image, revision)
    if tuple(map(int, sys.argv[1][1:].split("."))) >= (1, 0, 0):
        expected = {kind: Path(f"{kind}.image-id.txt").read_text().strip() for kind in USERS}
        for path in ("applications.json", "recovery.json", "monitoring.json"):
            report = json.loads(Path(path).read_text())
            if report["commit"] != revision:
                raise ValueError(f"Unexpected source commit in {path}")
            if path == "applications.json" and report["image_ids"] != expected:
                raise ValueError("Catalog ran different images")
        for log in ("smoke.log", "integration-smoke.log"):
            if f"Edge user 65532:65532, image {expected['edge']}" not in Path(log).read_text().splitlines():
                raise ValueError(f"Wrong edge in {log}")
        print("PASS  Both lab managers used the released images at this commit")
