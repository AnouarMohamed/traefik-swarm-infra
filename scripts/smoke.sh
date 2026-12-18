#!/usr/bin/env bash
# Disposable GitHub-hosted runner only. Use local TLS and synthetic credentials.
set -euo pipefail
[[ ${RUNNER_ENVIRONMENT:-} == github-hosted ]]
docker swarm init --advertise-addr "$(hostname -I | awk '{print $1}')" >/dev/null
docker network create --driver overlay --attachable traefik-net
docker volume create letsencrypt
docker volume create traefik-logs
export TRAEFIK_AUTH_USERS="probe:$(openssl passwd -apr1 lab-only)"
sed -e '/certificatesresolvers\./d' \
    -e 's/tls.certresolver=leresolver/tls=true/' \
    -e 's/traefik.itorchestra.com/127.0.0.1/g' \
    traefik/traefik.stack.yml > "$RUNNER_TEMP/edge.yml"
docker stack deploy -c "$RUNNER_TEMP/edge.yml" traefik
trap 'docker service ps traefik_RP --no-trunc' EXIT
url=https://127.0.0.1/dashboard/
curl -4kfsS --retry 20 --retry-all-errors --retry-delay 3 -u probe:lab-only "$url" -o /dev/null
docker stack services traefik
check() {
    local expected=$1 actual
    shift
    actual=$(curl -4ksS -o /dev/null -w '%{http_code}' "$@")
    echo "HTTP $actual  $probe  ${*: -1}  (expected $expected)"
    [[ $actual == "$expected" ]]
}
probe=redirect check 301 http://127.0.0.1/dashboard/
probe=anonymous check 401 "$url"
probe=wrong-password check 401 -u probe:invalid "$url"
probe=authenticated check 200 -u probe:lab-only "$url"
probe=unknown-host check 404 -H 'Host: unknown.invalid' "$url"
python3 - <<'PY'
from base64 import b64encode
from playwright.sync_api import sync_playwright
with sync_playwright() as tool:
    browser = tool.chromium.launch(channel="chrome")
    page = browser.new_page(ignore_https_errors=True, extra_http_headers={"Authorization":"Basic " + b64encode(b"probe:lab-only").decode()}, viewport={"width":1440,"height":980})
    page.on("response", lambda r: print(r.status, r.url))
    page.goto("https://127.0.0.1/dashboard/", wait_until="domcontentloaded")
    print(page.locator("body").inner_text()[:250])
    page.get_by_text("websecure").first.wait_for()
    page.wait_for_timeout(1000)
    page.screenshot(path="dist/dashboard.png", full_page=True)
    page.goto("https://127.0.0.1/dashboard/#/http/routers")
    page.get_by_text("http-catchall").first.wait_for()
    page.wait_for_timeout(1000)
    page.screenshot(path="dist/routers.png", full_page=True)
    browser.close()
PY
