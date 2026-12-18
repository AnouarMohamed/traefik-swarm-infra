#!/usr/bin/env bash
# Test local image IDs, never a running Swarm or operator volume.
set -euo pipefail
kind=${1:?edge, wordpress or superset}
case $kind in
    edge) context=traefik ;;
    wordpress) context=wordpress-apps ;;
    superset) context=superset ;;
    *) exit 2 ;;
esac
image="ito/$kind:ci"
mkdir -p dist
work=$(mktemp -d)
cid=
cleanup() {
    if [[ -n $cid ]]; then docker rm -fv "$cid" >/dev/null; fi
    rm -rf "$work"
}
trap cleanup EXIT
docker build --label "org.opencontainers.image.source=https://github.com/$GITHUB_REPOSITORY" \
    --label "org.opencontainers.image.revision=$GITHUB_SHA" \
    --label "org.opencontainers.image.title=Swarm $kind" -t "$image" "$context"
docker image inspect "$image" --format '{{.Id}}' > "dist/$kind.image-id.txt"
user=$(docker image inspect "$image" --format '{{.Config.User}}')
[[ -n $user && ${user%%:*} != root && ${user%%:*} != 0 ]]
echo "$kind runtime user: $user"

case $kind in
    edge)
        cid=$(docker run -d --read-only --cap-drop ALL "$image" \
            --ping.entrypoint=health --entrypoints.health.address=127.0.0.1:8082)
        ;;
    wordpress)
        cid=$(docker run -d "$image")
        ;;
    superset)
        openssl rand -hex 48 > "$work/key"
        chmod 0444 "$work/key"
        if docker run --rm --entrypoint python "$image" -c 'import runpy; runpy.run_path("/app/superset_config.py")' > "$work/no-key" 2>&1; then
            echo 'Superset accepted a missing key' >&2
            exit 1
        fi
        grep -q 'FileNotFoundError.*superset-key' "$work/no-key"
        echo 'PASS  Superset rejected missing runtime key'
        cid=$(docker run -d -v "$work/key:/run/secrets/superset-key:ro" "$image")
        ;;
esac

for _ in {1..90}; do
    status=$(docker inspect "$cid" --format '{{.State.Status}}/{{.State.Health.Status}}')
    case $status in
        running/healthy) break ;;
        running/starting) sleep 3 ;;
        *) break ;;
    esac
done
if [[ $status != running/healthy ]]; then
    docker logs --tail 30 "$cid" >&2
    echo "$kind failed its health check ($status)" >&2
    exit 1
fi
echo "PASS  $kind $status"
if [[ $kind == superset ]]; then
    docker exec -i "$cid" python - < scripts/check_superset.py
elif [[ $kind == wordpress ]]; then
    docker exec "$cid" php -r 'exit(ini_get("upload_max_filesize")==="500M" ? 0 : 1);'
fi
scripts/scan-image.sh "$image" "dist/$kind.trivy.json" "dist/$kind.spdx.json"
if [[ ${USE_CANDIDATES:-false} == true ]]; then
    docker image save "$image" | gzip -n -1 > "$kind.tar.gz"
fi
