# Security boundaries

## What is enforced

| Boundary | Control | How to verify |
| --- | --- | --- |
| External traffic | Only edge ports 80 and 443 may be published. HTTPS uses a resolver and HTTP redirects. | [Swarm policy](../policy/swarm.rego), [HTTP probes](../scripts/smoke.sh) |
| Docker manager | Traefik contacts an internal HAProxy service over an encrypted overlay. Only discovery reads and health checks are accepted. | [Exact path and method rules](../traefik/docker-api.cfg), real service-list, secret, container and POST probes |
| Credentials | Traefik reads htpasswd from a Swarm secret. Superset reads its key at process start. Each WordPress stack has a separate password file. | [Secret inventory](SECRETS_AND_VOLUMES.md) |
| Images | Stack policy requires a digest. The three custom-image builds reject fixable critical findings and fixable high-severity OS findings; upstream catalog images are inventoried separately. | [Scanner gate](../scripts/scan-image.sh) |
| Changes | Full history Gitleaks, ShellCheck, Checkov on Dockerfiles, Trivy config and Conftest run in CI. | [Workflow](../.github/workflows/release.yml) |

Gitleaks has one fingerprint exception for the public disposable credential in commit `91cce1a`. CI now generates a random password per run. Report findings privately through the repository owner's security contact. Never attach raw secret values, backups or ACME storage.

## Remaining exposure

- The Docker socket is equivalent to host administration. A read-only bind alone cannot prevent API writes. Only the filtered discovery proxy and optional Portainer agent receive the socket. Compromise of either socket holder remains serious. The proxy can read service metadata, so environment values and labels must be non-sensitive.
- Per-backend encrypted overlays isolate routed applications. Traefik and the shared MySQL server connect to multiple application networks and remain trusted boundaries. Network isolation does not replace application authentication.
- The demo certificate never proves public certificate issuance. Check an external endpoint with a trusted CA and confirm the anonymous challenge and authenticated response.
- Superset uses same-origin defaults. Enable embedding only with a reviewed frame policy, guest token key and authorized origins. Never reuse a key from a published legacy image. For existing metadata, follow the [Superset re-encryption procedure](https://superset.apache.org/admin-docs/configuration/configuring-superset/).
- Portainer remains optional and highly privileged. See [restricted management](OPERATIONS.md#restricted-management) for the node placement, transport and IP limitations.
- Application images are pinned to freeze reviewed content. Rebuild and rescan when security updates appear. A passing gate can still contain high findings or vulnerabilities without a published fix.

## Reading the image reports

For v1.0.0, the gate checks every package class for fixable critical findings and the operating system for fixable high findings. The reports retain all severities. A missing fixed version means the scanner supplied no upgrade for the detected package. It does not establish that the issue is harmless.

- WordPress inherits Debian's libxml2. [Debian tracks CVE-2026-6653](https://security-tracker.debian.org/tracker/CVE-2026-6653) in the version seen in the scan. Review any XML ingestion or import paths before enabling them. Rebuild when a patched package is available.
- The Superset scan also lists high-severity findings with fixes outside the declared ranges for cryptography, msgpack and PyArrow. Affected deployments need an application-specific exposure review. Test a compatible upstream upgrade in isolation before use.
- Recheck the signed digest with a fresh vulnerability database. Scan counts are snapshots and may change even when the digest stays the same.

## Superset dependency review

The image installs the Apache Superset 6.1.0 wheel on [Python 3.11](https://superset.apache.org/admin-docs/6.1.0/installation/pypi/). The [lock file](../superset/requirements.txt) pins runtime distributions and their SHA-256 hashes. Regenerate it with the command in its header, review the diff, then rebuild. The build tools stay in a separate stage.

The [single override](../superset/overrides.in) selects Pillow 13.0.0, outside [Superset's declared range](https://pypi.org/pypi/apache-superset/6.1.0/json). The previous range includes versions affected by [CVE-2026-112393](https://github.com/advisories/GHSA-332p-7hrc-92wf) and other decoder issues. No vulnerability is excluded from the scanner. This downstream combination lacks upstream support. [The application check](../scripts/check_superset.py) rejects additional version conflicts, checks codec support and fetches the login page and a JavaScript bundle. It does not test every chart, export, connector or report. Revisit the exception on every update and test your workloads before adoption.

The single-server example uses local SQLite metadata and initializes roles on startup. Use a separately backed-up metadata database, a migration plan and a dedicated account provisioning workflow before scaling or handling production data.
