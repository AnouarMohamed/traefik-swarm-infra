#!/usr/bin/env bash
# Run in a directory containing the release assets.
set -euo pipefail
version=${1:?usage: verify-release.sh vMAJOR.MINOR.PATCH [--images]}
[[ $version =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]]
identity="https://github.com/AnouarMohamed/traefik-swarm-infra/.github/workflows/release.yml@refs/tags/$version"
trust=(--certificate-identity "$identity" --certificate-oidc-issuer https://token.actions.githubusercontent.com)
cosign verify-blob "${trust[@]}" --bundle SHA256SUMS.sigstore.json SHA256SUMS
sha256sum --check --strict SHA256SUMS
python3 "$(dirname "$0")/check_archives.py" "$version"
if [[ ${2:-} == --images ]]; then
    for kind in edge wordpress superset; do
        ref=$(<"$kind.digest.txt")
        [[ $ref == "ghcr.io/anouarmohamed/traefik-swarm-infra/$kind@sha256:"* ]]
        cosign verify "${trust[@]}" "$ref" >/dev/null
        echo "Verified $ref"
    done
fi
