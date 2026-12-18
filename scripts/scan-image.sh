#!/usr/bin/env bash
# Scan a local image from a tar stream without mounting the Docker socket.
set -euo pipefail
name=${1:?supply a local image name}
report=${2:?supply a report file}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
docker save "$name" -o "$work/image.tar"
# Analyze the same archive in both tools, without access to the host daemon.
if [[ -n ${3:-} ]]; then
    mkdir "$work/scratch"
    docker run --rm --network none --user "$(id -u):$(id -g)" \
        -e SYFT_CHECK_FOR_APP_UPDATE=false -e XDG_CACHE_HOME=/tmp/.cache \
        -v "$work/image.tar:/input/image.tar:ro" -v "$work/scratch:/tmp" \
        anchore/syft:v1.58.0@sha256:1be4f32a53fdf0e20751603b88a26853044648089a017cc5cad7f5778a9fda03 \
        scan docker-archive:/input/image.tar -o spdx-json > "$3"
    jq -e '.spdxVersion == "SPDX-2.3" and (.packages | length > 0)' "$3" >/dev/null
    jq -r '"SPDX packages: " + (.packages | length | tostring)' "$3"
fi
docker run --rm -v "$work:/input:ro" \
    -v "ito-trivy-cache:/root/.cache/trivy" aquasec/trivy:0.77.0@sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36 \
    image --input /input/image.tar --scanners vuln --format json --no-progress > "$report"
jq -e '.Results | length > 0' "$report" >/dev/null
jq -r '[.Results[]?.Vulnerabilities[]?] | group_by(.Severity)[] | "\(.[0].Severity) \(length)"' "$report"
# Preserve the full report. The gate considers a finding fixable only when
# Trivy lists a version for the detected distribution or language package.
jq -r '.Results[] as $result | $result.Vulnerabilities[]?
    | select((.FixedVersion // "") != "")
    | select(.Severity == "CRITICAL" or (.Severity == "HIGH" and $result.Class == "os-pkgs"))
    | [.Severity, .VulnerabilityID, .PkgName, .InstalledVersion, .FixedVersion] | @tsv' \
    "$report" > "$work/blocked"
if [[ -s $work/blocked ]]; then
    cat "$work/blocked"
    echo 'Refusing an image with fixable critical or high OS findings' >&2
    exit 1
fi
echo "PASS  $name has no fixable critical findings or fixable high OS findings"
