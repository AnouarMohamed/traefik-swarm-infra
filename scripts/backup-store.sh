#!/usr/bin/env bash
# Encrypt and transfer an already consistent recovery bundle using restic.
set -euo pipefail
umask 077
bundle=${1:?supply a private recovery bundle directory}
: "${RESTIC_REPOSITORY:?configure the destination repository}"
: "${RESTIC_PASSWORD_FILE:?configure a private restic password file}"
[[ -d $bundle && -r $RESTIC_PASSWORD_FILE ]]
(cd "$bundle" && sha256sum --check --strict SHA256SUMS)
restic backup --json --tag swarm-recovery "$bundle"
restic check
