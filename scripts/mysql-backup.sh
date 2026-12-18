#!/usr/bin/env bash
# Dump one InnoDB schema from a task on the selected node. Never print client credentials.
set -euo pipefail
umask 077
if [[ $# != 4 || ! $3 =~ ^[A-Za-z0-9_][A-Za-z0-9_-]*$ ]]; then
    echo 'Usage: mysql-backup.sh NODE_CONTEXT SERVICE DATABASE NEW_DIRECTORY' >&2
    exit 2
fi
engine=(docker --context "$1")
service=$2
database=$3
target=$4
task=$("${engine[@]}" ps --quiet --filter "label=com.docker.swarm.service.name=$service")
if [[ ! $task =~ ^[a-f0-9]{12}$ ]]; then
    echo "Expected one running $service task on the selected node" >&2
    exit 1
fi
"${engine[@]}" exec "$task" sh -c 'test -r /run/secrets/backup-client'
mkdir -m 0700 -- "$target"
cd -- "$target"
trap 'rm -f -- dump.partial' EXIT
"${engine[@]}" exec "$task" mysqldump --defaults-extra-file=/run/secrets/backup-client \
    --single-transaction --quick --no-tablespaces --hex-blob --set-gtid-purged=OFF \
    --routines --events --triggers --databases "$database" | gzip -n > dump.partial
gzip -t dump.partial
mv -- dump.partial "$database.sql.gz"
sha256sum "$database.sql.gz" > SHA256SUMS
sha256sum --check SHA256SUMS
