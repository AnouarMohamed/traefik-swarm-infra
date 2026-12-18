#!/usr/bin/env bash
# Trusted release job only. Verify the exact artifact produced by the read-only build job.
set -euo pipefail
[[ $GITHUB_REF_TYPE == tag && $GITHUB_REF_NAME =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]]
kind=${1:?supply image name}
case $kind in edge|wordpress|superset) ;; *) exit 2 ;; esac
repository="ghcr.io/${GITHUB_REPOSITORY,,}/$kind"
tag="$repository:$GITHUB_REF_NAME"
expected=$(<"dist/$kind.image-id.txt")
docker load -i "$kind.tar.gz"
[[ $(docker image inspect "ito/$kind:ci" --format '{{.Id}}') == "$expected" ]]
docker tag "ito/$kind:ci" "$tag"
docker push "$tag" | tee "$RUNNER_TEMP/push.log"
digest=$(sed -nE 's/^.*digest: (sha256:[0-9a-f]{64}).*/\1/p' "$RUNNER_TEMP/push.log")
[[ $digest =~ ^sha256:[a-f0-9]{64}$ ]]
ref="$repository@$digest"
docker pull "$ref" >/dev/null
[[ $(docker image inspect "$ref" --format '{{.Id}}') == "$expected" ]]
mkdir -p signed
cosign sign --yes --bundle "signed/$kind.sigstore.json" "$ref"
cosign verify --certificate-identity "https://github.com/$GITHUB_WORKFLOW_REF" \
    --certificate-oidc-issuer https://token.actions.githubusercontent.com "$ref" >/dev/null
printf '%s\n' "$ref" > "signed/$kind.digest.txt"
echo "PASS  Signature and image ID verified for $ref"
