#!/usr/bin/env bash
# Run in an isolated directory so local .env files are never modified or logged.
set -euo pipefail
cd "$(dirname "$0")/.."
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
export BASE_DOMAIN=example.invalid
export LETSENCRYPT_EMAIL=ci@example.invalid TRAEFIK_HOST=edge.example.invalid
export PORTAINER_ADMIN_CIDRS=192.0.2.4/32 MONGO_ADMIN_CIDRS=192.0.2.4/32
# Stand-ins for locally built images until a release digest is selected.
export TRAEFIK_IMAGE=traefik:v3.8.3@sha256:06107e29a84b949f5c194b49407c5d09370ebc7e43d4fb1ae2b4652231cf7fb7
export WORDPRESS_IMAGE=wordpress:7.2.0-php8.4-apache@sha256:00612fa4596cd40e43a7f193c72286bb78019f175f37c00d7ed41be40c0454f3
export SUPERSET_IMAGE=apache/superset:6.1.0@sha256:16b50bbef6648912a79e3293d418fefa743ce555d36c5af6b85d859119ed7f88
mkdir -p "$work/rendered"
for file in */*.stack.yml */*-stack.yml wordpress-apps/*/*.stack.yml; do
    [[ -f "$file" ]] || continue
    echo "Checking $file"
    dir=$work/$(dirname "$file")
    mkdir -p "$dir"
    cp "$file" "$work/$file"
    if [[ -f $(dirname "$file")/sample.env ]]; then
        cp "$(dirname "$file")/sample.env" "$dir/.env"
    fi
    docker stack config -c "$work/$file" > "$work/rendered/$(basename "$file")"
done
policy_run() {
    local command=$1
    shift
    if command -v conftest >/dev/null; then
        conftest "$command" --policy policy "$@"
    else
        docker run --rm --network none -v "$PWD/policy:/policy:ro" -v "$work:/checks:ro" \
            openpolicyagent/conftest:v0.71.1@sha256:0e77cdf7c1fcde035f3c579e4aaa6664ee2a8be5777eaa9af9f520cdd02280c0 "$command" --policy /policy "${@/#$work//checks}"
    fi
}
policy_run verify
policy_run test "$work/rendered"/*.yml

# Prove that removing the database boundary makes the gate fail.
sed '/^  db:$/a\    ports: [{target: 27017, published: 27017, protocol: tcp}]' \
    "$work/rendered/mongo.stack.yml" > "$work/exposed.yml"
if policy_run test "$work/exposed.yml" > "$work/rejection" 2>&1; then
    echo 'An exposed database passed policy' >&2
    exit 1
fi
cat "$work/rejection"
grep -Fq 'db: publishing port 27017 outside the edge is forbidden' "$work/rejection"
echo 'PASS  Deliberately exposed MongoDB was rejected before deployment'
