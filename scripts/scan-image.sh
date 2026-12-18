#!/usr/bin/env bash
# Scan a local image from a tar stream without mounting the Docker socket.
set -euo pipefail
name=${1:?supply a local image name}
report=${2:?supply a report file}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
docker save "$name" -o "$work/image.tar"
docker run --rm -v "$work:/input:ro" \
    -v "ito-trivy-cache:/root/.cache/trivy" aquasec/trivy:0.77.0@sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36 \
    image --input /input/image.tar --scanners vuln --format json --no-progress > "$report"
jq -e '.Results | length > 0' "$report" >/dev/null
jq -r '[.Results[]?.Vulnerabilities[]?] | group_by(.Severity)[] | "\(.[0].Severity) \(length)"' "$report"
jq -e '[.Results[]?.Vulnerabilities[]? | select(.Severity=="CRITICAL" and (.FixedVersion // "") != "")] | length == 0' \
    "$report" >/dev/null || {
    jq -r '.Results[]?.Vulnerabilities[]? | select(.Severity=="CRITICAL" and (.FixedVersion // "") != "") | [.VulnerabilityID,.PkgName,.InstalledVersion,.FixedVersion] | @tsv' "$report"
    echo "Refusing an image with fixable critical findings" >&2
    exit 1
}
echo "PASS  $name has no fixable critical findings"
