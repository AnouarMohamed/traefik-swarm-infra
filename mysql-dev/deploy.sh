#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
exec bash ../scripts/deploy.sh "mysql-dev-stack.yml" "mysql-dev" "$@"
