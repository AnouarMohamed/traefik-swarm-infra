#!/usr/bin/env bash
# Test the genuine v0.5.0 recovery capture, modifying only disposable copies.
set -euo pipefail
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cp docs/evidence/v0.5.0/{recovery.png,SHA256SUMS,SHA256SUMS.sigstore.json} "$work"
cd "$work"
verify=(cosign verify-blob --bundle SHA256SUMS.sigstore.json
    --certificate-identity https://github.com/AnouarMohamed/traefik-swarm-infra/.github/workflows/release.yml@refs/tags/v0.5.0
    --certificate-oidc-issuer https://token.actions.githubusercontent.com SHA256SUMS)
"${verify[@]}"
grep -E '  recovery\.png$' SHA256SUMS > original.sha256
sha256sum --check --strict original.sha256
printf X >> recovery.png
if sha256sum --check --strict original.sha256 > screenshot-check 2>&1; then
    echo 'Changed screenshot unexpectedly accepted' >&2
    exit 1
fi
grep -q 'recovery.png: FAILED' screenshot-check
echo 'PASS  SHA-256 rejected a one-byte change to the recovery screenshot'

# Recomputing the hash cannot produce a matching release signature.
new=$(sha256sum recovery.png)
sed -i "/  recovery\\.png$/c\\$new" SHA256SUMS
sha256sum --check --strict --ignore-missing SHA256SUMS
if "${verify[@]}" > signature-check 2>&1; then
    echo 'Changed checksum list unexpectedly accepted' >&2
    exit 1
fi
if ! grep -Eqi 'invalid signature|signature verification failed|digest mismatch' signature-check; then
    cat signature-check >&2
    exit 1
fi
echo 'PASS  Cosign rejected the rewritten checksum list'
