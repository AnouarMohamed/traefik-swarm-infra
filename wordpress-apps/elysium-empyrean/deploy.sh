#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
exec bash ../../scripts/deploy.sh "elysium-empyrean.stack.yml" "elysium-empyrean" "$@"
