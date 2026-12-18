#!/usr/bin/env bash
# Run on demand. No background container has access to the daemon.
set -euo pipefail
context=${1:?usage: cleanup/deploy.sh CONTEXT [--apply]}
engine=(docker --context "$context")
label=label=io.itorchestra.disposable=true
"${engine[@]}" image ls --filter "$label" --filter dangling=true
if [[ ${2:-} == --apply ]]; then
    # Docker asks for confirmation. Only explicitly labelled, dangling images qualify.
    "${engine[@]}" image prune --filter "$label" --filter until=72h
fi
