#!/usr/bin/env bash
# Restore into a new directory without touching an existing deployment.
set -euo pipefail
umask 077
snapshot=${1:?supply a full snapshot ID}
target=${2:?supply a new restore directory}
[[ $snapshot =~ ^[0-9a-f]{64}$ ]]
: "${RESTIC_REPOSITORY:?configure the repository}"
: "${RESTIC_PASSWORD_FILE:?configure the restic password file}"
mkdir -m 0700 -- "$target"
restic restore "$snapshot" --target "$target" --verify
