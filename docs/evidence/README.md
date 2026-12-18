# Swarm evidence

Open any screenshot at full resolution. The linked run identifies the exact commit, job and runner. Use `python3 scripts/check_evidence.py --signatures` with Cosign 3 from the repository root to verify the original files. Releases before v0.4.0 have checksums only.

## v0.5.0 · Task loss, credential rotation, rollback and restore

[Run 50330791612](https://github.com/AnouarMohamed/traefik-swarm-infra/actions/runs/50330791612) · [Checksums](v0.5.0/SHA256SUMS) · [Release](https://github.com/AnouarMohamed/traefik-swarm-infra/releases/tag/v0.5.0)

[Recovery report](v0.5.0/recovery.json) · [Terminal output](v0.5.0/recovery.txt) · [HTTPS probe log](v0.5.0/smoke.log) · [Signed checksum bundle](v0.5.0/SHA256SUMS.sigstore.json)

Swarm replaced the killed edge and returned authenticated HTTP 200 after 15.845 seconds. The new credential worked and the old one returned 401. A deliberately broken update paused. The route recovered 3.543 seconds after the rollback command. MySQL restored 500 randomized rows into a separate empty instance and every ordered row matched. See the [timing definitions](../RECOVERY.md).

[![Swarm service state, rollback status, credentials and matching MySQL restore hash](v0.5.0/recovery.png)](v0.5.0/recovery.png)

The [policy test](v0.5.0/policy.txt) first checks all real templates. The red line is an expected rejection of an exposed MongoDB port on a temporary copy.

[![Conftest passes the stack catalog and blocks a published MongoDB port](v0.5.0/policy.png)](v0.5.0/policy.png)

The v0.5.0 recovery drill used a separate build of the same source. Starting with v1.0.0 both labs load the same images as the publisher. The publisher checked [the edge digest](v0.5.0/edge.digest.txt) against its workflow identity. [The build log](v0.5.0/edge.build.txt) records the runtime user and inventory count.

[![Cosign validates the registry digest, signing certificate and transparency log](v0.5.0/signature.png)](v0.5.0/signature.png)

## v0.4.0 · Signed container images and scanner results

[Run 50328953835](https://github.com/AnouarMohamed/traefik-swarm-infra/actions/runs/50328953835) · [Checksums](v0.4.0/SHA256SUMS) · [Release](https://github.com/AnouarMohamed/traefik-swarm-infra/releases/tag/v0.4.0)

All three builds ran as non-root users. The publisher checked the Docker image IDs before and after the push, then signed the registry digests. [Verify the signed checksums](../RELEASE.md) with the [Sigstore bundle](v0.4.0/SHA256SUMS.sigstore.json). The release includes the full SPDX and Trivy JSON files.

| Tested image | Registry reference | Image ID | SPDX packages | Critical | High |
| --- | --- | --- | ---: | ---: | ---: |
| [Traefik](v0.4.0/edge.build.txt) | [Digest](v0.4.0/edge.digest.txt) | [ID](v0.4.0/edge.image-id.txt) | 370 | 0 | 0 |
| [WordPress](v0.4.0/wordpress.build.txt) | [Digest](v0.4.0/wordpress.digest.txt) | [ID](v0.4.0/wordpress.image-id.txt) | 264 | 1 | 110 |
| [Superset](v0.4.0/superset.build.txt) | [Digest](v0.4.0/superset.digest.txt) | [ID](v0.4.0/superset.image-id.txt) | 277 | 0 | 70 |

WordPress carried CVE-2026-6653 in libxml2 with no fixed version in that scan. The gate blocks fixable critical findings. See the [Superset compatibility exception](../SECURITY.md#superset-dependency-review).

## v0.3.0 · Traffic, logs and an authentication alert

[Run 50326198533](https://github.com/AnouarMohamed/traefik-swarm-infra/actions/runs/50326198533) · [Checksums](v0.3.0/SHA256SUMS) · [Release](https://github.com/AnouarMohamed/traefik-swarm-infra/releases/tag/v0.3.0)

The [query results](v0.3.0/monitoring.json) and [run log](v0.3.0/monitoring.txt) cover a controlled burst of HTTPS requests. Prometheus counted 100 requests and 28 authentication challenges. The redirect probe was up. The estimated p95 was 4.7 ms on loopback during this run.

[![Grafana shows HTTPS traffic, p95 latency, CPU and memory](v0.3.0/grafana.png)](v0.3.0/grafana.png)

Alloy forwarded Traefik access logs to Loki. The query returned 28 HTTP 401 records, matching the counter above.

[![Grafana log panel displaying timestamped HTTP 401 records from Loki](v0.3.0/loki.png)](v0.3.0/loki.png)

The test deliberately crossed the threshold of 15 challenges in a minute. Alertmanager received the warning locally. No external notification was sent.

[![Expanded TraefikAuthFailures warning in Alertmanager](v0.3.0/alertmanager.png)](v0.3.0/alertmanager.png)

## v0.2.0 · Non-root edge and Docker API isolation

[Run 50284536698](https://github.com/AnouarMohamed/traefik-swarm-infra/actions/runs/50284536698) · [Checksums](v0.2.0/SHA256SUMS) · [Release](https://github.com/AnouarMohamed/traefik-swarm-infra/releases/tag/v0.2.0)

The [probe log](v0.2.0/smoke.log) shows a non-root edge with one replica, a successful service listing and three denied API calls. The [policy run](v0.2.0/policy.txt) deliberately exposes a database in a temporary file. Its rejection is a required assertion. The [Trivy result](v0.2.0/edge-scan.txt) covers the minimal edge.

[![Traefik 3 HTTP dashboard](v0.2.0/dashboard.png)](v0.2.0/dashboard.png)

[![Redirect, local ping and protected API routes](v0.2.0/routers.png)](v0.2.0/routers.png)

## v0.1.0 · Traefik 2 baseline

[Run 50278707247](https://github.com/AnouarMohamed/traefik-swarm-infra/actions/runs/50278707247) · [Raw output](v0.1.0/smoke.log) · [Checksums](v0.1.0/SHA256SUMS) · [Release](https://github.com/AnouarMohamed/traefik-swarm-infra/releases/tag/v0.1.0)

The dashboard opened after successful authentication with a temporary account. The anonymous and invalid requests both returned 401. This single-node lab used a local certificate and did not request a public certificate.

### Router rules

The HTTP catch-all handles the redirect. The TLS router matches the loopback host and serves the internal API.

[![Traefik HTTP and HTTPS router rules](v0.1.0/routers.png)](v0.1.0/routers.png)

### Dashboard

[![Traefik 2 dashboard showing the two entry points, routers, services and middleware](v0.1.0/dashboard.png)](v0.1.0/dashboard.png)
