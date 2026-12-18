#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
docker --context "${1:?usage: build.sh CONTEXT}" build -t ito/wordpress:dev -f Dockerfile .
