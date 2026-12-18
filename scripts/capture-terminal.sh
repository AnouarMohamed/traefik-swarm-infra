#!/usr/bin/env bash
# Record the actual terminal window on a private X display, including the command lines.
set -euo pipefail
mode=${1:?policy, recovery or signature}
[[ ${RUNNER_ENVIRONMENT:-} == github-hosted && ${GITHUB_ACTIONS:-} == true ]]
if [[ -z ${WINDOWID:-} ]]; then
    sudo apt-get update -qq
    sudo apt-get install -y --no-install-recommends xterm xvfb xauth imagemagick fonts-dejavu-core
    export RECEIPT_DIR="$PWD/dist"
    if [[ $mode == signature ]]; then RECEIPT_DIR="$PWD/signed"; fi
    xvfb-run -a -s "-screen 0 1800x1200x24" xterm +sb -geometry 110x32 \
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
case $mode in
    policy)
        cat dist/policy.txt
        ;;
    recovery)
        docker service ls --format 'table {{.Name}}\t{{.Replicas}}\t{{.Ports}}'
        docker service inspect rollback-probe --format '{{.UpdateStatus.State}}'
        jq -r '.tests | to_entries[] | [.key, .value.elapsed_seconds, "seconds"] | @tsv' dist/recovery.json
        jq '.tests.secret_rotation, .tests.mysql_restore' dist/recovery.json
        ;;
    signature)
        cat signed/edge.digest.txt
        jq '.packages | length' dist/edge.spdx.json
        jq '[.Results[]?.Vulnerabilities[]?] | length' dist/edge.trivy.json
        cosign verify --certificate-identity "https://github.com/$GITHUB_WORKFLOW_REF" \
            --certificate-oidc-issuer https://token.actions.githubusercontent.com \
            "$(cat signed/edge.digest.txt)" >/dev/null
        echo "cosign exit status $?"
        ;;
    *) exit 2 ;;
esac
{ set +x; } 2>/dev/null
sleep 0.5
import -window "$WINDOWID" "$RECEIPT_DIR/$mode.png"
