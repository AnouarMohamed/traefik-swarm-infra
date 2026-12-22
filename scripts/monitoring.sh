#!/usr/bin/env bash
set -euo pipefail
[[ ${RUNNER_ENVIRONMENT:-} == github-hosted && ${GITHUB_ACTIONS:-} == true ]]
# The parent directory is private to the runner. The mounted file must be readable by UID 472.
secret_dir=$(mktemp -d)
export GRAFANA_PASSWORD_FILE=$secret_dir/admin
openssl rand -hex 24 > "$GRAFANA_PASSWORD_FILE"
chmod 0444 "$GRAFANA_PASSWORD_FILE"
export ALERT_PROOF_TOKEN
ALERT_PROOF_TOKEN=$(openssl rand -hex 24)
export ALERT_PROOF_RECEIPT="$secret_dir/receipt.json"
export ALERTMANAGER_CONFIG="$secret_dir/alertmanager.json"
python3 - <<'CONFIG'
import json,os
from pathlib import Path
base={"route":{"receiver":"proof","group_by":["alertname"],"group_wait":"1s","group_interval":"10s","repeat_interval":"4h"},"receivers":[{"name":"proof","webhook_configs":[{"url":"http://host.docker.internal:18093/"+os.environ["ALERT_PROOF_TOKEN"],"send_resolved":True}]}]}
Path(os.environ["ALERTMANAGER_CONFIG"]).write_text(json.dumps(base))
CONFIG
chmod 0444 "$ALERTMANAGER_CONFIG"
python3 scripts/alert-receiver.py &
receiver_pid=$!
trap 'kill "$receiver_pid" 2>/dev/null || true' EXIT
compose=(docker compose -f monitoring/compose.yml)
trap '"${compose[@]}" ps; "${compose[@]}" logs --no-color --tail 10 prometheus blackbox loki alloy cadvisor alertmanager >&2' ERR
"${compose[@]}" config -q
"${compose[@]}" pull --quiet
"${compose[@]}" run --rm --no-deps --entrypoint /bin/promtool prometheus check config /etc/prometheus/prometheus.yml
"${compose[@]}" run --rm --no-deps --entrypoint /bin/amtool alertmanager check-config /etc/alertmanager/alertmanager.yml
"${compose[@]}" up -d
python3 scripts/monitoring.py
