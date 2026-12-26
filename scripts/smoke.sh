#!/usr/bin/env bash
# Disposable GitHub-hosted runner only. Never target an existing Swarm.
set -euo pipefail
[[ ${RUNNER_ENVIRONMENT:-} == github-hosted && ${GITHUB_ACTIONS:-} == true ]]
[[ $(docker info --format '{{.Swarm.LocalNodeState}}') == inactive ]]
mkdir -p dist
export LAB_HTTP_PORT=${LAB_HTTP_PORT:-18080} LAB_HTTPS_PORT=${LAB_HTTPS_PORT:-18443}
echo "CI host publication: HTTP $LAB_HTTP_PORT, HTTPS $LAB_HTTPS_PORT (deployment templates remain 80/443)"
sudo ss -ltnp "( sport = :$LAB_HTTP_PORT or sport = :$LAB_HTTPS_PORT )"
docker swarm init --advertise-addr "$(hostname -I | awk '{print $1}')" >/dev/null
docker info --format '{{.Swarm.Cluster.ID}}' > "$RUNNER_TEMP/proof-swarm-id"
docker network create --driver overlay traefik-net
while IFS= read -r network; do
    docker network create --driver overlay --opt encrypted "$network"
done < scripts/edge-networks.txt
docker volume create letsencrypt
docker volume create traefik-logs
umask 077
openssl rand -hex 24 > "$RUNNER_TEMP/dashboard-pass"
htpasswd -niB probe < "$RUNNER_TEMP/dashboard-pass" | docker secret create traefik-users-v1 - >/dev/null
export TRAEFIK_HOST=127.0.0.1 TRAEFIK_IMAGE=ito/edge:ci
if [[ ${USE_CANDIDATES:-false} != true ]]; then
    docker build -t "$TRAEFIK_IMAGE" traefik
fi
docker image inspect "$TRAEFIK_IMAGE" --format 'Edge user {{.Config.User}}, image {{.Id}}'

sed -e '/certificatesresolvers\./d' -e '/tls.certresolver=/d' \
    -e "s/published: 80$/published: $LAB_HTTP_PORT/" \
    -e "s/published: 443$/published: $LAB_HTTPS_PORT/" \
    -e "/redirectscheme.scheme=https/a\\        - \"traefik.http.middlewares.redirect-to-https.redirectscheme.port=$LAB_HTTPS_PORT\"" \
    traefik/traefik.stack.yml > "$RUNNER_TEMP/edge.yml"
cp traefik/docker-api.cfg "$RUNNER_TEMP/"
scripts/lab-tls.sh
docker stack deploy --resolve-image never -c "$RUNNER_TEMP/edge.yml" -c "$RUNNER_TEMP/tls-stack.yml" traefik
trap 'docker stack ps --no-trunc traefik; docker service logs --tail 20 traefik_RP >&2' EXIT
url=https://127.0.0.1:$LAB_HTTPS_PORT/dashboard/
auth="probe:$(<"$RUNNER_TEMP/dashboard-pass")"
curl -4fsS --cacert "$RUNNER_TEMP/lab-ca.crt" --max-time 5 --retry 30 --retry-all-errors --retry-delay 3 -u "$auth" "$url" -o /dev/null
docker stack services traefik
echo 'PASS  HTTPS verified the lab certificate chain and loopback identity'
if curl --silent --max-time 5 --cacert "$RUNNER_TEMP/lab-ca.crt" --noproxy '*' \
    --resolve "wrong.invalid:$LAB_HTTPS_PORT:127.0.0.1" "https://wrong.invalid:$LAB_HTTPS_PORT/" -o /dev/null; then
    echo 'Unexpected TLS acceptance for wrong.invalid' >&2
    exit 1
else
    [[ $? == 60 ]]
    echo 'PASS  HTTPS rejected a hostname outside the certificate SANs (curl 60)'
fi

check() {
    local probe=$1 expected=$2 actual
    shift 2
    actual=$(curl -4sS --cacert "$RUNNER_TEMP/lab-ca.crt" --max-time 8 -o /dev/null -w '%{http_code}' "$@")
    echo "HTTP $actual  $probe  ${*: -1}  (expected $expected)"
    [[ $actual == "$expected" ]]
}
check redirect 301 "http://127.0.0.1:$LAB_HTTP_PORT/dashboard/"
check anonymous 401 "$url"
check wrong-password 401 -u "probe:$(openssl rand -hex 12)" "$url"
check authenticated 200 -u "$auth" "$url"
check unknown-host 404 -H 'Host: unknown.invalid' "$url"

# Exercise the same proxy used by Traefik from the edge network namespace.
edge=$(docker ps -q --filter label=com.docker.swarm.service.name=traefik_RP)
for test in GET:/services:200 GET:/secrets:403 GET:/containers/json:403 POST:/_ping:403; do
    IFS=: read -r method path expected <<< "$test"
    status=$(docker run --rm --network "container:$edge" curlimages/curl:8.17.0@sha256:935d9100e9ba842cdb060de42472c7ca90cfe9a7c96e4dacb55e79e560b3ff40 \
        -sS -o /dev/null -w '%{http_code}' -X "$method" "http://docker-api:2375$path")
    echo "Discovery proxy $method $path returned $status (expected $expected)"
    [[ $status == "$expected" ]]
done
if [[ ${1:-} != catalog ]]; then python3 scripts/capture.py; fi
