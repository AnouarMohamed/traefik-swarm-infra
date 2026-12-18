"""Check every published screenshot and transcript in the local gallery."""

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GALLERY = ROOT / "docs/evidence"
WORKFLOW = "https://github.com/AnouarMohamed/traefik-swarm-infra/.github/workflows/release.yml"


def verify(folder, signatures):
    if not re.fullmatch(r"v\d+\.\d+\.\d+", folder.name):
        raise ValueError(f"Unexpected release folder {folder}")
    sums = folder / "SHA256SUMS"
    bundle = folder / "SHA256SUMS.sigstore.json"
    signed = tuple(map(int, folder.name[1:].split("."))) >= (0, 4, 0)
    if signed and not bundle.is_file():
        raise ValueError(f"Missing signature bundle for {folder.name}")
    if signed and signatures:
        subprocess.run([
            "cosign", "verify-blob", "--bundle", str(bundle),
            "--certificate-identity", f"{WORKFLOW}@refs/tags/{folder.name}",
            "--certificate-oidc-issuer", "https://token.actions.githubusercontent.com", str(sums),
        ], check=True)
    hashes = {}
    for line in sums.read_text().splitlines():
        digest, name = line.split("  ", 1)
        if name in hashes or Path(name).name != name or not re.fullmatch("[0-9a-f]{64}", digest):
            raise ValueError(f"Invalid checksum record in {sums}")
        hashes[name] = digest

    items = sorted(set(folder.iterdir()) - {sums, bundle})
    gallery = (GALLERY / "README.md").read_text()
    if not items:
        raise ValueError(f"Empty evidence directory {folder}")
    for item in items:
        if item.is_symlink() or hashlib.sha256(item.read_bytes()).hexdigest() != hashes.get(item.name):
            raise ValueError(f"Missing or invalid release checksum for {item}")
        if item.suffix == ".png" and f"]({item.relative_to(GALLERY)})" not in gallery:
            raise ValueError(f"Screenshot is missing from the gallery: {item}")
        if item.suffix == ".json" and (ROOT / ".git").exists():
            commit = json.loads(item.read_text()).get("commit")
            ref = subprocess.run(["git", "rev-parse", "--verify", "--quiet", f"refs/tags/{folder.name}^{{commit}}"],
                                 cwd=ROOT, capture_output=True, text=True)
            if commit and ref.returncode == 0 and commit != ref.stdout.strip():
                raise ValueError(f"Report {item} points to a different commit")
    print(f"PASS  {folder.name}  {len(items)} original release assets")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--signatures", action="store_true", help="verify bundles with Cosign 3 for v0.4.0+")
    args = parser.parse_args()
    for folder in sorted(GALLERY.glob("v*")):
        verify(folder, args.signatures)


if __name__ == "__main__":
    main()
