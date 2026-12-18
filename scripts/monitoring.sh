#!/usr/bin/env bash
set -euo pipefail
[[ ${RUNNER_ENVIRONMENT:-} == github-hosted && ${GITHUB_ACTIONS:-} == true ]]
# The parent directory is private to the runner. The mounted file must be readable by UID 472.
secret_dir=$(mktemp -d)
export GRAFANA_PASSWORD_FILE=$secret_dir/admin
openssl rand -hex 24 > "$GRAFANA_PASSWORD_FILE"
chmod 0444 "$GRAFANA_PASSWORD_FILE"
compose=(docker compose -f monitoring/compose.yml)
trap '"${compose[@]}" ps; "${compose[@]}" logs --no-color --tail 10 prometheus blackbox loki alloy cadvisor alertmanager >&2' ERR
"${compose[@]}" config -q
"${compose[@]}" pull --quiet
"${compose[@]}" run --rm --no-deps --entrypoint /bin/promtool prometheus check config /etc/prometheus/prometheus.yml
"${compose[@]}" run --rm --no-deps --entrypoint /bin/amtool alertmanager check-config /etc/alertmanager/alertmanager.yml
"${compose[@]}" up -d
python3 scripts/monitoring.py
