#!/usr/bin/env bash
# Provision only the application's named edge overlays in the supplied context.
set -euo pipefail
context=${1:?supply a Docker manager context}
engine=(docker --context "$context")
[[ $("${engine[@]}" info --format '{{.Swarm.ControlAvailable}}') == true ]]
while IFS= read -r network; do
    [[ $network =~ ^edge-[a-z0-9-]+$ ]]
    if "${engine[@]}" network inspect "$network" >/dev/null 2>&1; then
        "${engine[@]}" network inspect "$network" | python3 -c '
import json,sys
n,=json.load(sys.stdin)
assert n["Driver"] == "overlay" and n["Scope"] == "swarm"
assert "encrypted" in n.get("Options", {}), "Existing network is not encrypted"
'
    else
        "${engine[@]}" network create --driver overlay --opt encrypted "$network"
    fi
done < "$(dirname "$0")/edge-networks.txt"
