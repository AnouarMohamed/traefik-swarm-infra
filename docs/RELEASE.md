# Releases

This infrastructure repository is distributed as a source archive. It does not build or publish the third-party container images referenced by the stacks.

The archive contains selected templates, scripts, and documentation from the checkout. It excludes local `.env` files, runtime state, keys, and the `dist/` folder. Each archive contains a `MANIFEST.json` with per-file SHA-256 hashes; the release also includes `SHA256SUMS` for the archive.

## Local package

From a clean checkout, run:

```bash
python3 scripts/package_release.py v0.1.0
cd dist && sha256sum -c SHA256SUMS
```

The package reads files directly from the HEAD commit. Local edits and untracked files are excluded.

## GitHub release

After merging the desired changes to `main`, create and push a semantic version tag. The release workflow checks shell syntax, builds the source archive, verifies its checksum, and attaches both files to a GitHub Release.

```bash
git tag v0.1.0
git push origin v0.1.0
```

Tag only a reviewed commit. The release archive is a reference template; deploying it still requires site-specific domains, Docker secrets, volumes, networks, and a security review.
