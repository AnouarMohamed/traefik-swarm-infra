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
    recovery = folder.name in {"fresh-machine", "glpi-recovery"}
    service_gallery = folder.name == "services"
    standalone = recovery or service_gallery
    if not standalone and not re.fullmatch(r"v\d+\.\d+\.\d+", folder.name):
        raise ValueError(f"Unexpected evidence folder {folder}")
    stem = "FRESH_RESTORE_SHA256SUMS" if recovery else "SERVICE_GALLERY_SHA256SUMS" if service_gallery else "SHA256SUMS"
    sums = folder / stem
    bundle = folder / (stem + ".sigstore.json")
    signed = standalone or tuple(map(int, folder.name[1:].split("."))) >= (0, 4, 0)
    workflow_refs = {
        "fresh-machine": "disaster-recovery.yml@refs/heads/verify/recovery/fresh-machine",
        "glpi-recovery": "glpi-recovery.yml@refs/heads/verify/recovery/glpi",
        "services": "service-gallery.yml@refs/heads/verify/recovery/glpi",
    }
    identity = (WORKFLOW.replace("release.yml", workflow_refs[folder.name]) if standalone
                else f"{WORKFLOW}@refs/tags/{folder.name}")
    if signed and not bundle.is_file():
        raise ValueError(f"Missing signature bundle for {folder.name}")
    if signed and signatures:
        subprocess.run([
            "cosign", "verify-blob", "--bundle", str(bundle),
            "--certificate-identity", identity,
            "--certificate-oidc-issuer", "https://token.actions.githubusercontent.com", str(sums),
        ], check=True)
    hashes = {}
    for line in sums.read_text().splitlines():
        digest, name = line.split("  ", 1)
        if name in hashes or Path(name).name != name or not re.fullmatch("[0-9a-f]{64}", digest):
            raise ValueError(f"Invalid checksum record in {sums}")
        hashes[name] = digest

    items = sorted(set(folder.iterdir()) - {sums, bundle})
    if standalone:
        items = [item for item in items if item.name != "README.md"]
        if {item.name for item in items} != set(hashes):
            raise ValueError("Standalone gallery must contain every signed asset")
    gallery = (GALLERY / "README.md").read_text()
    if not items:
        raise ValueError(f"Empty evidence directory {folder}")
    for item in items:
        if item.is_symlink() or hashlib.sha256(item.read_bytes()).hexdigest() != hashes.get(item.name):
            raise ValueError(f"Missing or invalid release checksum for {item}")
        if item.suffix == ".png" and f"]({item.relative_to(GALLERY)})" not in gallery:
            raise ValueError(f"Screenshot is missing from the gallery: {item}")
        if not standalone and item.suffix == ".json" and (ROOT / ".git").exists():
            commit = json.loads(item.read_text()).get("commit")
            ref = subprocess.run(["git", "rev-parse", "--verify", "--quiet", f"refs/tags/{folder.name}^{{commit}}"],
                                 cwd=ROOT, capture_output=True, text=True)
            if commit and ref.returncode == 0 and commit != ref.stdout.strip():
                raise ValueError(f"Report {item} points to a different commit")
    if recovery:
        source = json.loads((folder / "fresh-source.json").read_text())
        restored = json.loads((folder / "fresh-restore.json").read_text())
        if (source["commit"] != restored["commit"] or source["run_id"] != restored["run_id"]
                or source["source"] != restored["source"]
                or (folder.name == "fresh-machine" and restored["source"]["machine_id_sha256"] == restored["destination"]["machine_id_sha256"])
                or restored["source"]["swarm_id"] == restored["destination"]["swarm_id"]
                or restored["source"]["image_ids"] != restored["destination"]["image_ids"]
                or not 0 < restored["rto_seconds"] <= restored["lab_budgets"]["rto_seconds"]
                or not 0 < restored["observed_rpo_window_seconds"] <= restored["lab_budgets"]["rpo_seconds"]
                or not source["source_volumes_removed"] or not restored["original_login_verified"]
                or not restored["source_volumes_removed"] or not restored["existing_volume_overwrite_refused"]
                or restored["lost_post_backup_records"] != 1
                or not restored["post_restore_restart_verified"] or restored["authenticated_write_http"] != 201):
            raise ValueError("Recovery reports do not describe a matching fresh-machine application restore")
        if folder.name == "glpi-recovery":
            if (not restored["attachment_link_verified"]
                    or any(restored["source"][key] == restored["destination"][key]
                           for key in ("vm_id_sha256", "boot_id_sha256"))):
                raise ValueError("GLPI attachment or independent VM identity was not verified")
    if service_gallery:
        report = json.loads((folder / "service-gallery.json").read_text())
        applications = json.loads((folder / "applications.json").read_text())
        required = {"jenkins", "portainer", "phpmyadmin", "mongo", "superset", "passbolt"}
        if (report["commit"] != applications["commit"] or report["source_address"] != "198.18.0.2"
                or not required <= set(report["screenshots"])
                or any(entry["file"] not in hashes for entry in report["screenshots"].values())):
            raise ValueError("Service screenshots lack matching catalog evidence")
    kind = "recovery" if recovery else "service" if service_gallery else "release"
    print(f"PASS  {folder.name}  {len(items)} original {kind} assets")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--signatures", action="store_true", help="verify release and recovery bundles with Cosign 3")
    args = parser.parse_args()
    for folder in sorted(GALLERY.glob("v*")):
        verify(folder, args.signatures)
    for name in ("fresh-machine", "glpi-recovery", "services"):
        if (GALLERY / name).is_dir():
            verify(GALLERY / name, args.signatures)


if __name__ == "__main__":
    main()
