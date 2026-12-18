#!/usr/bin/env bash
# Load only the release candidates from the read-only image jobs on a fresh runner.
set -euo pipefail
[[ ${RUNNER_ENVIRONMENT:-} == github-hosted && ${GITHUB_ACTIONS:-} == true ]]
[[ ${USE_CANDIDATES:-false} == true && $# -gt 0 ]]
for kind in "$@"; do
    case "$kind" in edge|wordpress|superset) ;; *) exit 2 ;; esac
    docker load --input "images/$kind.tar.gz"
    expected=$(<"images/$kind.image-id.txt")
    actual=$(docker image inspect "ito/$kind:ci" --format '{{.Id}}')
    [[ $actual == "$expected" ]]
    echo "PASS  loaded tested $kind image $actual"
done
