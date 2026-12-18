#!/usr/bin/env bash
# Run in a clean checkout. Never send repository content to a hosted scanner.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p dist
scan=(docker run --rm --network none -v "$PWD:/src:ro" -w /src)
"${scan[@]}" -e GIT_CONFIG_COUNT=1 -e GIT_CONFIG_KEY_0=safe.directory -e GIT_CONFIG_VALUE_0=/src \
    zricethezav/gitleaks:v8.30.1@sha256:c00b6bd0aeb3071cbcb79009cb16a60dd9e0a7c60e2be9ab65d25e6bc8abbb7f git --redact --no-banner --log-opts=--all .
echo 'PASS  Gitleaks scanned Git history'
"${scan[@]}" bridgecrew/checkov:3.4.15@sha256:acd111fb24e3d81856817aa2fbd113f39f0d40fcc895fb7670e5421731a053bc -d /src --framework dockerfile \
    --skip-download --compact --quiet
echo 'PASS  Checkov Dockerfiles'
docker run --rm -v "$PWD:/src:ro" aquasec/trivy:0.77.0@sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36 config \
    --severity HIGH,CRITICAL --exit-code 1 --skip-dirs /src/.git /src
echo 'PASS  Trivy configuration scan'
