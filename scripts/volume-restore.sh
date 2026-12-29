#!/usr/bin/env bash
# Restore authenticated cold archives only into newly created volumes.
set -euo pipefail
context=${1:?supply Docker context}
bundle=${2:?supply a verified recovery bundle directory}
shift 2
[[ $# -gt 0 ]]
: "${BACKUP_HELPER_IMAGE:?set a verified image digest containing GNU tar}"
[[ $BACKUP_HELPER_IMAGE =~ @sha256:[0-9a-f]{64}$ ]]
engine=(docker --context "$context")
(cd "$bundle" && sha256sum --check --strict SHA256SUMS)
for volume in "$@"; do
    [[ $volume =~ ^[a-zA-Z0-9][a-zA-Z0-9_.-]*$ && -f $bundle/$volume.tar ]]
    if "${engine[@]}" volume inspect "$volume" >/dev/null 2>&1; then
        echo "Refusing to overwrite existing volume $volume" >&2
        exit 1
    fi
done
for volume in "$@"; do
    "${engine[@]}" volume create "$volume"
    "${engine[@]}" run --rm -i --network none --read-only --entrypoint tar \
        --mount "type=volume,src=$volume,dst=/restore" "$BACKUP_HELPER_IMAGE" \
        --numeric-owner --same-owner --acls --xattrs -C /restore -xpf - < "$bundle/$volume.tar"
    echo "Restored cold archive into new volume $volume"
done
