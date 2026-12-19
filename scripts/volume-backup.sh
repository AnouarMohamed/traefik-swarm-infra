#!/usr/bin/env bash
# Capture explicitly named, quiesced local volumes through an explicit Docker context.
set -euo pipefail
umask 077
context=${1:?supply Docker context}
target=${2:?supply a new private output directory}
shift 2
[[ $# -gt 0 ]]
: "${BACKUP_HELPER_IMAGE:?set a verified image digest containing GNU tar}"
[[ $BACKUP_HELPER_IMAGE =~ @sha256:[0-9a-f]{64}$ ]]
engine=(docker --context "$context")
for volume in "$@"; do
    [[ $volume =~ ^[a-zA-Z0-9][a-zA-Z0-9_.-]*$ ]]
    "${engine[@]}" volume inspect "$volume" >/dev/null
    if [[ -n $("${engine[@]}" ps --quiet --filter "volume=$volume") ]]; then
        echo "Refusing active volume $volume. Quiesce its workload first." >&2
        exit 1
    fi
done
mkdir -m 0700 -- "$target"
trap 'rm -f -- "$target"/*.partial' EXIT
for volume in "$@"; do
    if [[ -n $("${engine[@]}" ps --quiet --filter "volume=$volume") ]]; then
        echo "A writer restarted on $volume" >&2
        exit 1
    fi
    "${engine[@]}" run --rm --network none --read-only --entrypoint tar \
        --mount "type=volume,src=$volume,dst=/source,readonly" "$BACKUP_HELPER_IMAGE" \
        --numeric-owner --acls --xattrs -C /source -cpf - . > "$target/$volume.tar.partial"
    tar -tf "$target/$volume.tar.partial" >/dev/null
    mv -- "$target/$volume.tar.partial" "$target/$volume.tar"
done
(cd "$target" && sha256sum ./*.tar > SHA256SUMS)
printf '%s\n' 'Capture complete. Keep writers stopped until every related volume has been captured.'
