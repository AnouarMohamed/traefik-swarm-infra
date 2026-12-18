#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
exec bash ../scripts/deploy.sh "mysql-stack.yml" "mysql-stack" "$@"
