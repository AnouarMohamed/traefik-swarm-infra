#!/usr/bin/env bash
# Record the actual terminal window on a private X display, including the command lines.
set -euo pipefail
mode=${1:?policy, recovery, services, applications or signature}
[[ ${RUNNER_ENVIRONMENT:-} == github-hosted && ${GITHUB_ACTIONS:-} == true ]]
if [[ -z ${WINDOWID:-} ]]; then
    if ! command -v xterm >/dev/null || ! command -v xvfb-run >/dev/null || ! command -v import >/dev/null; then
        sudo apt-get update -qq
        sudo apt-get install -y --no-install-recommends xterm xvfb xauth imagemagick fonts-dejavu-core
    fi
    export RECEIPT_DIR="$PWD/dist"
    if [[ $mode == signature ]]; then RECEIPT_DIR="$PWD/signed"; fi
    rows=32
    if [[ $mode == applications ]]; then rows=38; fi
    if [[ $mode == signature ]]; then rows=25; fi
    if [[ $mode == policy ]]; then rows=30; fi
    if [[ $mode == recovery ]]; then rows=36; fi
    if [[ $mode == volume-recovery ]]; then rows=38; fi
    if [[ $mode == fresh-restore ]]; then rows=40; fi
    xvfb-run -a -s "-screen 0 1800x1200x24" xterm +sb -b 18 -geometry "106x$rows" \
        -xrm 'XTerm*color1: #ff9085' -xrm 'XTerm*color2: #8fe5a0' \
        -xrm 'XTerm*color4: #8dc9ff' -xrm 'XTerm*color12: #8dc9ff' \
        -fa 'DejaVu Sans Mono' -fs 14 -bg '#10171e' -fg '#edf3fa' \
        -e bash "$0" "$mode"
    test -s "$RECEIPT_DIR/$mode.png"
    exit 0
fi
cd "$GITHUB_WORKSPACE"
export TERM=xterm-256color PAGER=cat
PS4='$ '
set -x
git --no-pager log -1 --format='%h %s'
{ set +x; } 2>/dev/null
case $mode in
    policy)
        set -x
        cat dist/policy.txt
        ;;
    recovery)
        set -x
        docker service ls --format 'table {{.Name}}\t{{.Replicas}}\t{{.Ports}}'
        docker service inspect rollback-probe --format '{{.UpdateStatus.State}}'
        jq -r '.tests | to_entries[] | "\(.key)   \(.value.elapsed_seconds)s"' dist/recovery.json
        jq -r '.tests.edge_replacement| "\(.previous) -> \(.replacement) \(.final_http)"' dist/recovery.json
        jq '.tests.secret_rotation, .tests.mysql_restore' dist/recovery.json
        ;;
    applications)
        set -x
        cat dist/applications.txt
        ;;
    volume-recovery)
        set -x
        cat dist/volume-recovery.txt
        jq '{archives, elapsed_seconds, encrypted_restore_match, scope}' dist/volume-recovery.json
        ;;
    fresh-restore)
        set -x
        cat dist/fresh-restore.txt
        docker service ls --format 'table {{.Name}}\t{{.Replicas}}'
        ;;
    services)
        set -x
        docker service ls --format 'table {{.Name}}\t{{.Replicas}}\t{{.Image}}'
        jq '.stacks | length' dist/applications.json
        jq '.https_routers | length' dist/applications.json
        ;;
    signature)
        set -x
        cat signed/edge.digest.txt
        jq '.packages | length' dist/edge.spdx.json
        jq '[.Results[]?.Vulnerabilities[]?] | length' dist/edge.trivy.json
        cosign verify --certificate-identity "https://github.com/$GITHUB_WORKFLOW_REF" \
            --certificate-oidc-issuer https://token.actions.githubusercontent.com \
            "$(cat signed/edge.digest.txt)" >/dev/null
        ;;
    *) exit 2 ;;
esac
{ set +x; } 2>/dev/null
sleep 0.5
import -window "$WINDOWID" "$RECEIPT_DIR/$mode.png"
