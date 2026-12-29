# Swarm evidence

[Latest signed release evidence](#v110--backend-isolation-webhook-delivery-and-encrypted-recovery) · [Pre-release hardening checks](hardening/README.md)

[Earlier host-publication checks](host-publication/README.md) document the intermediate branch. Historical release evidence below retains its original measurements.

Open any screenshot at full resolution. The linked run identifies the exact commit, job and runner. Use `python3 scripts/check_evidence.py --signatures` with Cosign 3 from the repository root to verify the original files. Releases before v0.4.0 have checksums only.

## GLPI recovery on a separate VM

[Complete signed GLPI evidence](glpi-recovery/README.md) · [Successful run](https://github.com/AnouarMohamed/traefik-swarm-infra/actions/runs/52550485952) · [Migration and procedure](../GLPI_RECOVERY.md)

**193.856 seconds recovery**, **46.854 seconds checkpoint age**, and one expected lost ticket. Original login, ticket content, attachment association and bytes, a new authenticated write, and persistence after restart all passed. Both source volumes were deleted; VM UUIDs, boot IDs and Swarm IDs differ.

[![Original GLPI evidence: restarted glpi ticket](glpi-recovery/restarted-glpi-ticket.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/989125abdbb030bb801a3e533c224fe89b1f876e/docs/evidence/glpi-recovery/restarted-glpi-ticket.png)

[![Original GLPI evidence: restarted glpi tickets](glpi-recovery/restarted-glpi-tickets.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/989125abdbb030bb801a3e533c224fe89b1f876e/docs/evidence/glpi-recovery/restarted-glpi-tickets.png)

[![Original GLPI evidence: source glpi ticket](glpi-recovery/source-glpi-ticket.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/989125abdbb030bb801a3e533c224fe89b1f876e/docs/evidence/glpi-recovery/source-glpi-ticket.png)

[![Original GLPI evidence: source glpi tickets](glpi-recovery/source-glpi-tickets.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/989125abdbb030bb801a3e533c224fe89b1f876e/docs/evidence/glpi-recovery/source-glpi-tickets.png)

[![Original GLPI evidence: restored glpi ticket](glpi-recovery/restored-glpi-ticket.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/989125abdbb030bb801a3e533c224fe89b1f876e/docs/evidence/glpi-recovery/restored-glpi-ticket.png)

[![Original GLPI evidence: restored glpi tickets](glpi-recovery/restored-glpi-tickets.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/989125abdbb030bb801a3e533c224fe89b1f876e/docs/evidence/glpi-recovery/restored-glpi-tickets.png)

[![Original GLPI evidence: fresh restore](glpi-recovery/fresh-restore.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/989125abdbb030bb801a3e533c224fe89b1f876e/docs/evidence/glpi-recovery/fresh-restore.png)

## Fresh-machine application recovery

[Successful run](https://github.com/AnouarMohamed/traefik-swarm-infra/actions/runs/52309251097) · [Complete signed evidence](fresh-machine/README.md) · [Timing definitions](../FRESH_MACHINE_RECOVERY.md)

WordPress and MySQL recovered on a different hosted VM after deleting the original volumes: **162.496 seconds RTO**, **52.347 seconds checkpoint age**, and **one expected lost post-backup record**. The original login and uploaded-file hash passed; an authenticated new write survived a database/application restart. This is a separate December 28 drill using v1.1.0 images, not part of the historical v1.1.0 release evidence.

[![Source WordPress with the deliberately unprotected later post](fresh-machine/source-wordpress.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/5e30fd7040f7bde86ce79f85cf57875776b8ee18/docs/evidence/fresh-machine/source-wordpress.png)

[![Recovered WordPress with the protected post and new authenticated write](fresh-machine/restored-wordpress.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/5e30fd7040f7bde86ce79f85cf57875776b8ee18/docs/evidence/fresh-machine/restored-wordpress.png)

[![Real terminal showing recovery checks and measured timings](fresh-machine/fresh-restore.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/5e30fd7040f7bde86ce79f85cf57875776b8ee18/docs/evidence/fresh-machine/fresh-restore.png)

## v1.1.0 · Backend isolation, webhook delivery and encrypted recovery

[Run 51076237373](https://github.com/AnouarMohamed/traefik-swarm-infra/actions/runs/51076237373) · [Signed checksums](v1.1.0/SHA256SUMS) · [Signature bundle](v1.1.0/SHA256SUMS.sigstore.json) · [Release downloads](https://github.com/AnouarMohamed/traefik-swarm-infra/releases/tag/v1.1.0)

These original captures and reports come from release commit `016df68246b63ffb594363565dfc817a32c340e7`. The release contains the exact tested Linux amd64 image archives, SBOMs, three custom-image scans and all 19 upstream scan reports in `catalog-scans.tar.gz`. All 51 assets are the signed checksum file, its signature bundle, and the 49 files covered by that checksum file. Review unresolved findings before deployment.

| Check | Observed result |
| --- | --- |
| Catalog | 15 stacks, 21 services, 15 HTTPS routes |
| Resource ceilings | CPU and memory limits on all 21 running catalog services |
| Client IP controls | 198.18.0.2 allowed and 198.18.0.3 denied through the same host-published edge |
| Backend isolation | 30 direct cross-site connections blocked |
| Database grants | 30 cross-site schema selections denied |
| Alert delivery | Firing TraefikAuthFailures alert received by the temporary HTTP webhook |
| Monitoring | 100 HTTPS requests; 28 HTTP 401 responses matched in Prometheus and Loki |
| Edge recovery | Authenticated HTTP 200 from a replacement container after 16.571 seconds |
| Rollback | Original response restored 3.542 seconds after rollback began |
| Logical MySQL recovery | 500 restored rows matched |
| Encrypted cold recovery | 20 volume archives restored with matching bytes in 83.475 seconds |

The two disposable single-manager labs use temporary credentials and local TLS. The cold recovery test restores archives to a fresh directory on the same host; it does not establish application startup from those archives, off-site recovery, scheduled backups or recovery of external secrets. Production paging, public certificate renewal, load capacity and multi-node failover remain operator checks. Portainer's public status endpoint does not establish administrative access.

[Application report](v1.1.0/applications.json) · [Raw probes](v1.1.0/applications.txt) · [Monitoring report](v1.1.0/monitoring.json) · [Recovery timings](v1.1.0/recovery.json) · [Volume recovery scope](v1.1.0/volume-recovery.json) · [Policy output](v1.1.0/policy.txt)

[![Application probes, separate client addresses and both isolation boundaries](v1.1.0/applications.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/d4efc0a79065489c53ed7a6c5ba43c358f603b3d/docs/evidence/v1.1.0/applications.png)

[![All 21 running Swarm services](v1.1.0/services.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/d4efc0a79065489c53ed7a6c5ba43c358f603b3d/docs/evidence/v1.1.0/services.png)

[![Encrypted recovery of 20 volume archives with matching hashes](v1.1.0/volume-recovery.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/d4efc0a79065489c53ed7a6c5ba43c358f603b3d/docs/evidence/v1.1.0/volume-recovery.png)

[![Live Grafana traffic, latency and resource metrics](v1.1.0/grafana.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/d4efc0a79065489c53ed7a6c5ba43c358f603b3d/docs/evidence/v1.1.0/grafana.png)

[![Actual Loki HTTP 401 access records](v1.1.0/loki.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/d4efc0a79065489c53ed7a6c5ba43c358f603b3d/docs/evidence/v1.1.0/loki.png)

[![Firing alert in Alertmanager](v1.1.0/alertmanager.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/d4efc0a79065489c53ed7a6c5ba43c358f603b3d/docs/evidence/v1.1.0/alertmanager.png)

[![Edge replacement, credential rotation, rollback and MySQL restore](v1.1.0/recovery.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/d4efc0a79065489c53ed7a6c5ba43c358f603b3d/docs/evidence/v1.1.0/recovery.png)

[![Policy checks and deliberate rejection of a published database port](v1.1.0/policy.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/d4efc0a79065489c53ed7a6c5ba43c358f603b3d/docs/evidence/v1.1.0/policy.png)

[![Cosign verifies the published edge digest](v1.1.0/signature.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/d4efc0a79065489c53ed7a6c5ba43c358f603b3d/docs/evidence/v1.1.0/signature.png)

[![Full application catalog in Traefik](v1.1.0/catalog-dashboard.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/d4efc0a79065489c53ed7a6c5ba43c358f603b3d/docs/evidence/v1.1.0/catalog-dashboard.png)

[![Full HTTPS router table](v1.1.0/catalog-routers.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/d4efc0a79065489c53ed7a6c5ba43c358f603b3d/docs/evidence/v1.1.0/catalog-routers.png)

[![Recovery runner dashboard before fault injection](v1.1.0/dashboard.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/d4efc0a79065489c53ed7a6c5ba43c358f603b3d/docs/evidence/v1.1.0/dashboard.png)

[![Recovery runner router rules](v1.1.0/routers.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/d4efc0a79065489c53ed7a6c5ba43c358f603b3d/docs/evidence/v1.1.0/routers.png)

The scans report 0 high/critical findings for the edge, 118 high and 1 critical for WordPress, and 59 high for Superset. Six Superset high-severity records have listed fixes outside the selected dependency ranges. The upstream inventory has 16 critical records with listed fixes. Only the custom-image builds enforce the release vulnerability gate. See [security scope](../SECURITY.md) and the complete signed release reports.

## v1.0.0 · Complete stack deployment and release verification

[Run 50385329516](https://github.com/AnouarMohamed/traefik-swarm-infra/actions/runs/50385329516) · [Checksums](v1.0.0/SHA256SUMS) · [Release](https://github.com/AnouarMohamed/traefik-swarm-infra/releases/tag/v1.0.0)

The [release workflow](../../.github/workflows/release.yml) created two independent single-node Swarms on GitHub-hosted runners. [The catalog report](v1.0.0/applications.json) records the image IDs used by running tasks. The [catalog startup](v1.0.0/integration-smoke.log) and [recovery startup](v1.0.0/smoke.log) record the same Traefik ID. Verify these captures against the [signed checksums](v1.0.0/SHA256SUMS.sigstore.json) with the [release verifier](../RELEASE.md).

[Stack deployment](#stack-deployment) · [Isolation tests](#isolation-tests) · [Recovery drills](#recovery-drills) · [Traffic and alerting](#traffic-and-alerting) · [Security policy](#security-policy) · [Image signatures](#image-signatures)

### Stack deployment

The manager ran **15 stacks and 21 services**. Every service reached 1/1. The application runner deployed the repository templates using a one-day CA and reserved test domains. These probes cover startup and access control. They do not run complete user journeys or prove public DNS.

[![Docker service ls showing all 21 running tasks, stack count and HTTPS router count](v1.0.0/services.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/6e0c6cc29fbcb50c67144a4ab8022b71b7fccda7/docs/evidence/v1.0.0/services.png)

The dashboard shows **18 HTTP routers**. The 15 HTTPS routes share the edge with three other rules for redirects, local ping and internal metrics. The HTTP services count describes Traefik backends, while Docker counts tasks and services separately.

[![Traefik 3 dashboard with 18 HTTP routers, 20 HTTP services and 9 middlewares](v1.0.0/catalog-dashboard.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/6e0c6cc29fbcb50c67144a4ab8022b71b7fccda7/docs/evidence/v1.0.0/catalog-dashboard.png)

[![Complete router list from the catalog runner with test names, TLS status and backend services](v1.0.0/catalog-routers.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/6e0c6cc29fbcb50c67144a4ab8022b71b7fccda7/docs/evidence/v1.0.0/catalog-routers.png)

### Isolation tests

Each WordPress account queried its own schema. MySQL returned error 1044 on all 30 attempts to select a different site's schema. Both restricted management routes returned 403 before the lab client was added to the allowlist. [Read every response](v1.0.0/applications.txt).

[![Application response codes, schema isolation checks, and denied administrator routes](v1.0.0/applications.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/6e0c6cc29fbcb50c67144a4ab8022b71b7fccda7/docs/evidence/v1.0.0/applications.png)

### Recovery drills

<details>
<summary>See the recovery runner before the fault</summary>

This runner starts with just the edge and its Docker API proxy. The four routers handle the dashboard, HTTP redirects, ping and metrics. The full application catalog runs on the other manager.

[![Traefik on the recovery runner before the fault](v1.0.0/dashboard.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/6e0c6cc29fbcb50c67144a4ab8022b71b7fccda7/docs/evidence/v1.0.0/dashboard.png)

[![Four active router rules on the recovery runner](v1.0.0/routers.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/6e0c6cc29fbcb50c67144a4ab8022b71b7fccda7/docs/evidence/v1.0.0/routers.png)

</details>

| Event | Observed outcome | Time in this run |
| --- | --- | ---: |
| Kill Traefik | A different container served the first authenticated 200 | 15.827 s |
| Replace the htpasswd secret | Previous password returned 401, replacement returned 200 | 15.116 s |
| Roll back an invalid service update | The original response body returned after rollback started | 3.551 s |
| Restore a compressed MySQL dump | All 500 rows matched on a different volume | 0.165 s |

The terminal shows 13.917 seconds for the entire failed update and rollback drill. The [JSON report](v1.0.0/recovery.json) also measures the 3.551 seconds from the rollback command to the first correct response. [Raw results](v1.0.0/recovery.txt) · [Timing definitions](../RECOVERY.md)

[![Terminal showing a completed Swarm rollback, new edge ID, password controls and a matching MySQL hash](v1.0.0/recovery.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/6e0c6cc29fbcb50c67144a4ab8022b71b7fccda7/docs/evidence/v1.0.0/recovery.png)

### Traffic and alerting

The [monitoring test](../../scripts/monitoring.py) sent 84 HTTPS requests including 26 anonymous requests. Two earlier [access checks](v1.0.0/smoke.log) also returned 401. Prometheus recorded 28 challenges, a successful redirect probe and an estimated p95 latency of 4.7 ms on loopback.

The script saved the [API sample](v1.0.0/monitoring.json) at 20:52:34 UTC with 95 total HTTPS requests. The next Grafana refresh shows 99. Both readings include the same 28 challenges. [Monitoring transcript](v1.0.0/monitoring.txt)

[![Live Grafana dashboard showing request rate, 401 count, latency, CPU and container memory](v1.0.0/grafana.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/6e0c6cc29fbcb50c67144a4ab8022b71b7fccda7/docs/evidence/v1.0.0/grafana.png)

The Loki API query returned 28 HTTP 401 records from Traefik through Alloy.

[![Grafana access-log panel showing timestamped 401 responses from Loki](v1.0.0/loki.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/6e0c6cc29fbcb50c67144a4ab8022b71b7fccda7/docs/evidence/v1.0.0/loki.png)

Alertmanager received the local warning when the challenge count crossed 15 in one minute. The lab receiver sends no external notifications.

[![Alertmanager showing the expanded TraefikAuthFailures warning](v1.0.0/alertmanager.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/6e0c6cc29fbcb50c67144a4ab8022b71b7fccda7/docs/evidence/v1.0.0/alertmanager.png)

### Security policy

The [policy transcript](v1.0.0/policy.txt) includes 12 Rego unit tests, 180 checks on real templates and an intentional failure on a disposable copy. That red line shows the policy rejecting a published MongoDB port. The [scan log](v1.0.0/security.txt) covers Gitleaks, Checkov and Trivy. The [integrity test](v1.0.0/integrity.txt) checks both changed screenshot bytes and a rewritten checksum list.

[![Terminal showing passing tests and the deliberate denial of a MongoDB port](v1.0.0/policy.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/6e0c6cc29fbcb50c67144a4ab8022b71b7fccda7/docs/evidence/v1.0.0/policy.png)

### Image signatures

The [publisher](../../scripts/sign-image.sh) compared each Docker image ID before and after the push. Cosign verified the digest against the identity of this repository's tagged workflow. Each image name links to the original build output.

| Package | Registry | Build | SPDX entries | Critical | High | High with fix |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| [edge](v1.0.0/edge.build.txt) | [Registry digest](v1.0.0/edge.digest.txt) | [Image ID](v1.0.0/edge.image-id.txt) | 370 | 0 | 0 | 0 |
| [wordpress](v1.0.0/wordpress.build.txt) | [Registry digest](v1.0.0/wordpress.digest.txt) | [Image ID](v1.0.0/wordpress.image-id.txt) | 264 | 1 | 110 | 0 |
| [superset](v1.0.0/superset.build.txt) | [Registry digest](v1.0.0/superset.digest.txt) | [Image ID](v1.0.0/superset.image-id.txt) | 251 | 0 | 55 | 6 |

The release gate rejects fixable critical findings and fixable high-severity OS findings. Review the [remaining risks](../SECURITY.md#reading-the-image-reports) and the full Trivy JSON files on the release before use.

[![Cosign checking the edge digest, certificate and transparency log entry](v1.0.0/signature.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/6e0c6cc29fbcb50c67144a4ab8022b71b7fccda7/docs/evidence/v1.0.0/signature.png)

## v0.5.0 · Task loss, credential rotation, rollback and restore

[Run 50330791612](https://github.com/AnouarMohamed/traefik-swarm-infra/actions/runs/50330791612) · [Checksums](v0.5.0/SHA256SUMS) · [Release](https://github.com/AnouarMohamed/traefik-swarm-infra/releases/tag/v0.5.0)

[Recovery report](v0.5.0/recovery.json) · [Terminal output](v0.5.0/recovery.txt) · [HTTPS probe log](v0.5.0/smoke.log) · [Signed checksum bundle](v0.5.0/SHA256SUMS.sigstore.json)

Swarm replaced the killed edge and returned authenticated HTTP 200 after 15.845 seconds. The new credential worked and the old one returned 401. A deliberately broken update paused. The route recovered 3.543 seconds after the rollback command. MySQL restored 500 randomized rows into a separate empty instance and every ordered row matched. See the [timing definitions](../RECOVERY.md).

[![Swarm service state, rollback status, credentials and matching MySQL restore hash](v0.5.0/recovery.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/6e0c6cc29fbcb50c67144a4ab8022b71b7fccda7/docs/evidence/v0.5.0/recovery.png)

The [policy test](v0.5.0/policy.txt) first checks all real templates. The red line is an expected rejection of an exposed MongoDB port on a temporary copy.

[![Conftest passes the stack catalog and blocks a published MongoDB port](v0.5.0/policy.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/6e0c6cc29fbcb50c67144a4ab8022b71b7fccda7/docs/evidence/v0.5.0/policy.png)

The v0.5.0 recovery drill used a separate build of the same source. Starting with v1.0.0 both labs load the same images as the publisher. The publisher checked [the edge digest](v0.5.0/edge.digest.txt) against its workflow identity. [The build log](v0.5.0/edge.build.txt) records the runtime user and inventory count.

[![Cosign validates the registry digest, signing certificate and transparency log](v0.5.0/signature.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/6e0c6cc29fbcb50c67144a4ab8022b71b7fccda7/docs/evidence/v0.5.0/signature.png)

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

[![Grafana shows HTTPS traffic, p95 latency, CPU and memory](v0.3.0/grafana.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/6e0c6cc29fbcb50c67144a4ab8022b71b7fccda7/docs/evidence/v0.3.0/grafana.png)

Alloy forwarded Traefik access logs to Loki. The query returned 28 HTTP 401 records, matching the counter above.

[![Grafana log panel displaying timestamped HTTP 401 records from Loki](v0.3.0/loki.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/6e0c6cc29fbcb50c67144a4ab8022b71b7fccda7/docs/evidence/v0.3.0/loki.png)

The test deliberately crossed the threshold of 15 challenges in a minute. Alertmanager received the warning locally. No external notification was sent.

[![Expanded TraefikAuthFailures warning in Alertmanager](v0.3.0/alertmanager.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/6e0c6cc29fbcb50c67144a4ab8022b71b7fccda7/docs/evidence/v0.3.0/alertmanager.png)

## v0.2.0 · Non-root edge and Docker API isolation

[Run 50284536698](https://github.com/AnouarMohamed/traefik-swarm-infra/actions/runs/50284536698) · [Checksums](v0.2.0/SHA256SUMS) · [Release](https://github.com/AnouarMohamed/traefik-swarm-infra/releases/tag/v0.2.0)

The [probe log](v0.2.0/smoke.log) shows a non-root edge with one replica, a successful service listing and three denied API calls. The [policy run](v0.2.0/policy.txt) deliberately exposes a database in a temporary file. Its rejection is a required assertion. The [Trivy result](v0.2.0/edge-scan.txt) covers the minimal edge.

[![Traefik 3 HTTP dashboard](v0.2.0/dashboard.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/6e0c6cc29fbcb50c67144a4ab8022b71b7fccda7/docs/evidence/v0.2.0/dashboard.png)

[![Redirect, local ping and protected API routes](v0.2.0/routers.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/6e0c6cc29fbcb50c67144a4ab8022b71b7fccda7/docs/evidence/v0.2.0/routers.png)

## v0.1.0 · Traefik 2 baseline

[Run 50278707247](https://github.com/AnouarMohamed/traefik-swarm-infra/actions/runs/50278707247) · [Raw output](v0.1.0/smoke.log) · [Checksums](v0.1.0/SHA256SUMS) · [Release](https://github.com/AnouarMohamed/traefik-swarm-infra/releases/tag/v0.1.0)

The dashboard opened after successful authentication with a temporary account. The anonymous and invalid requests both returned 401. This single-node lab used a local certificate and did not request a public certificate.

### Router rules

The HTTP catch-all handles the redirect. The TLS router matches the loopback host and serves the internal API.

[![Traefik HTTP and HTTPS router rules](v0.1.0/routers.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/6e0c6cc29fbcb50c67144a4ab8022b71b7fccda7/docs/evidence/v0.1.0/routers.png)

### Dashboard

[![Traefik 2 dashboard showing the two entry points, routers, services and middleware](v0.1.0/dashboard.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/6e0c6cc29fbcb50c67144a4ab8022b71b7fccda7/docs/evidence/v0.1.0/dashboard.png)
