# Release verification

[GitHub Releases](https://github.com/AnouarMohamed/traefik-swarm-infra/releases) contains the template archive, logs, live captures and checksums. Releases from v0.4.0 also include SPDX inventories, Trivy JSON reports, immutable image references and Sigstore verification bundles.

## Verify a download

Use the trusted [verifier](../scripts/verify-release.sh) and [archive checker](../scripts/check_archives.py) from the same checkout, Python 3.10+ and Cosign 3. Run the following from a checkout, changing the version to the tag under review.

```bash
version=v1.1.0
repo=AnouarMohamed/traefik-swarm-infra
mkdir -p "dist/$version"
gh release download "$version" --repo "$repo" --dir "dist/$version"
(
  cd "dist/$version"
  ../../scripts/verify-release.sh "$version"
)
```

The verifier validates the signed checksum list against GitHub's OIDC issuer and the exact workflow path and tag. It then checks every listed file with SHA-256. This binds the archive, image digests, SBOMs, screenshots, and logs to the same release. Releases before v0.4.0 have checksums only.

The verifier also checks each source file in `MANIFEST.json`. From v0.5.0 it reads the Docker archives without loading or extracting them. It checks each image configuration ID, layer hash, platform, runtime user and source revision. From v1.0.0 it compares those IDs to the services running in the catalog and verifies both lab managers used the published edge image. For v0.5.0 the recovery job built its own edge from the same source and logged its own image ID.

To verify the registry signatures as well, pass `--images` to the verifier. Authenticate to GHCR with a read-only credential if required. Pull by the verified digest, never by a floating tag. Use the verified files from the download directory to set the stack variables.

```bash
export TRAEFIK_IMAGE="$(cat "dist/$version/edge.digest.txt")"
export WORDPRESS_IMAGE="$(cat "dist/$version/wordpress.digest.txt")"
export SUPERSET_IMAGE="$(cat "dist/$version/superset.digest.txt")"
docker pull "$TRAEFIK_IMAGE"
```

The images target Linux amd64. Each container was built from a restricted build context. The build job checks that each runtime is non-root and healthy, saves the image, generates a Syft SPDX inventory and scans it with Trivy. A fixable critical finding fails the job. From v1.0.0 the gate also rejects fixable high-severity OS findings. The v1.1.0 release also includes `catalog-scans.tar.gz`, containing complete Trivy reports and image references for all 19 pinned upstream images. These scans do not apply the custom-image vulnerability gate and contain unresolved critical findings. The archive is covered by the signed checksum list.

Review [remaining findings](SECURITY.md#reading-the-image-reports) with the full scan results.

```bash
jq -r '.Results[]?.Vulnerabilities[]? | [.Severity,.VulnerabilityID,.PkgName,.FixedVersion] | @tsv' dist/"$version"/*.trivy.json
```

## Use the image archives

Starting with v0.5.0, the release also carries each tested Docker archive. This is useful for offline inspection or when registry permissions limit access. Run the verification above first. Loading restores the local tag `ito/<kind>:ci` and may replace that tag. Use a clean Docker context.

```bash
(
  set -eu
  cd "dist/$version"
  for kind in edge wordpress superset; do
    docker load --input "$kind.tar.gz"
    test "$(docker image inspect "ito/$kind:ci" --format '{{.Id}}')" = "$(cat "$kind.image-id.txt")"
  done
)
```

The image ID identifies the image configuration, while the registry digest identifies the manifest. A Swarm deployment still needs a digest accessible to all nodes. If you mirror an archive, validate the registry's resulting digest and signature policy before use.

## Publish a new version

1. Choose a clean commit on `main` that passed the [workflow](../.github/workflows/release.yml). Review the stack changes and the security reports.
2. Create a new `vMAJOR.MINOR.PATCH` Git tag on that commit and push the tag. Never move a published tag.
3. Tag jobs build and test every image before granting a separate job package write and OIDC permissions. The publisher checks the loaded image ID, pushes to GHCR, pulls the registry digest, checks the ID again and signs the immutable reference. It immediately verifies the workflow identity on the signature.
4. The release job packages the same commit, signs the checksums and publishes the assets after verification. Check the release using the procedure above. Copy the unmodified captures and matching results into [the evidence gallery](evidence/README.md) in a follow-up commit so the evidence points to the exact tested tag.
5. Keep embedded PNG paths relative so the gallery also works offline. For full-size links, use the raw GitHub URL at the commit that added each capture. Check a click from the rendered gallery while signed out. GitHub's file viewer can fail to follow a `?raw=1` redirect during navigation.

## Local archive

```bash
python3 scripts/package_release.py v1.1.0
(cd dist && sha256sum --check SHA256SUMS)
```

The packager uses Git, Python 3 and GNU gzip. It selects committed files from HEAD, normalizes the timestamp and file modes, and writes a per-file SHA-256 list into `MANIFEST.json`. Untracked files and local edits are excluded. Local archives are unsigned. The tarball includes the reference configuration and prior evidence. Actual deployments still need operator-provided domains, networks, volumes and runtime secrets.
