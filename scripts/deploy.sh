#!/usr/bin/env bash
# Called from each stack directory. Never change the operator's global context.
set -euo pipefail
stack_file=$1
name=$2
context=${3:?pass a Docker context to deploy.sh}
policy="$(cd "$(dirname "$0")/../policy" && pwd)"
engine=(docker --context "$context")
"${engine[@]}" stack config -c "$stack_file" | conftest test --policy "$policy" --parser yaml -
[[ $("${engine[@]}" info --format '{{.Swarm.ControlAvailable}}') == true ]] || {
  echo 'A Swarm manager is required' >&2
  exit 1
}
"${engine[@]}" stack deploy -c "$stack_file" "$name"
