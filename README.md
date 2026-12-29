# Traefik on Docker Swarm

This repository runs six WordPress sites, MySQL, MongoDB, Superset, Passbolt, GLPI, Jenkins and Portainer behind a single Traefik edge. The edge runs without root privileges. A restricted HAProxy service gives it read access to Swarm discovery data.

[Evidence gallery](docs/evidence/README.md) · [Workflow runs](https://github.com/AnouarMohamed/traefik-swarm-infra/actions/workflows/release.yml) · [Release downloads](https://github.com/AnouarMohamed/traefik-swarm-infra/releases) · [Verification guide](docs/RELEASE.md) · [Architecture](docs/ARCHITECTURE.md)

## GLPI: verified recovery and screenshots

A fresh VM restored GLPI and MySQL after both original data volumes were deleted. Recovery took **193.856 seconds**. The checkpoint was **46.854 seconds** old, with one expected lost ticket. The original administrator logged in, the ticket attachment matched its original hash, and a new authenticated ticket survived restart.

### Restored ticket and attachment

[![Actual GLPI ticket with its restored attachment after database and application restart](docs/evidence/glpi-recovery/restarted-glpi-ticket.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/989125abdbb030bb801a3e533c224fe89b1f876e/docs/evidence/glpi-recovery/restarted-glpi-ticket.png)

### Original and new tickets after restart

[![Actual GLPI list showing the protected ticket and the new authenticated write](docs/evidence/glpi-recovery/restarted-glpi-tickets.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/989125abdbb030bb801a3e533c224fe89b1f876e/docs/evidence/glpi-recovery/restarted-glpi-tickets.png)

[Before/after screenshots and signed proof](docs/evidence/glpi-recovery/README.md) · [Successful workflow](https://github.com/AnouarMohamed/traefik-swarm-infra/actions/runs/52550485952) · [Measured checks](docs/evidence/glpi-recovery/fresh-restore.json) · [Reproduce the drill](docs/GLPI_RECOVERY.md)

**Existing GLPI deployments:** the template now mounts the image's actual data directory, `/var/glpi`. Preserve the old installation's actual volume before redeploying; see the [migration procedure](docs/GLPI_RECOVERY.md#existing-deployment-migration). The old `/var/www/html/glpi` archive did not protect active GLPI data.

## Hardening verification

The [hardening evidence](docs/evidence/README.md#v110--backend-isolation-webhook-delivery-and-encrypted-recovery) verifies host publication with separate allowed and denied clients. All 21 catalog services now have resource limits and all HTTPS routers have rate limiting. The lab also blocks 30 direct cross-site backend connections, delivers an alert to a test webhook, and restores 20 encrypted cold volume archives with matching bytes. [Deployment migration notes](docs/HARDENING.md) describe the changed contracts.

The [full upstream scan inventory](docs/evidence/catalog-review/findings.json) contains unresolved findings, including 16 critical findings with listed fixes. A successful inventory job means scans completed. It does not mean those images satisfy the release vulnerability gate.

## Verified CI deployment

The [v1.1.0 release job](https://github.com/AnouarMohamed/traefik-swarm-infra/actions/runs/51076237373) deployed **15 stacks and 21 services** on a disposable Swarm. Traefik served **15 HTTPS routes**. The dashboard also counts the redirect, ping and metrics routers. Click any screenshot to view it at full resolution.

[![Traefik dashboard showing 18 healthy HTTP routers, 20 services and 9 middlewares](docs/evidence/v1.1.0/catalog-dashboard.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/d4efc0a79065489c53ed7a6c5ba43c358f603b3d/docs/evidence/v1.1.0/catalog-dashboard.png)

[View all running services](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/d4efc0a79065489c53ed7a6c5ba43c358f603b3d/docs/evidence/v1.1.0/services.png) · [Read the router table](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/d4efc0a79065489c53ed7a6c5ba43c358f603b3d/docs/evidence/v1.1.0/catalog-routers.png) · [Inspect the report and image IDs](docs/evidence/v1.1.0/applications.json)

### Site isolation and access control

All six WordPress accounts queried their own schema. MySQL denied all **30 cross-site schema selections**. Portainer and Mongo Express allowed source 198.18.0.2 while rejecting 198.18.0.3. Separate backend networks blocked all **30 direct cross-site connections**. The Docker API proxy permitted service discovery and denied secret reads, container listing and writes.

[![Terminal showing the six WordPress schema checks, denied admin requests and HTTPS responses](docs/evidence/v1.1.0/applications.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/d4efc0a79065489c53ed7a6c5ba43c358f603b3d/docs/evidence/v1.1.0/applications.png)

[Read the application probes](docs/evidence/v1.1.0/applications.txt) · [Check TLS and Docker API results](docs/evidence/v1.1.0/smoke.log) · [See Conftest block a public MongoDB port](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/d4efc0a79065489c53ed7a6c5ba43c358f603b3d/docs/evidence/v1.1.0/policy.png) · [Check tamper detection](docs/evidence/v1.1.0/integrity.txt)

### Monitoring and alerting

The test triggered an alert with a burst of anonymous requests. Prometheus and Grafana counted 100 HTTPS requests and **28 authentication challenges**, matching the 28 HTTP 401 records in Loki. Alertmanager delivered the firing alert to the test webhook. The estimated p95 latency was 4.7 ms on loopback.

[![Live Grafana charts showing traffic, p95 latency, HTTP 401 responses and the firing alert](docs/evidence/v1.1.0/grafana.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/d4efc0a79065489c53ed7a6c5ba43c358f603b3d/docs/evidence/v1.1.0/grafana.png)

[Open the Loki logs](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/d4efc0a79065489c53ed7a6c5ba43c358f603b3d/docs/evidence/v1.1.0/loki.png) · [See the active alert](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/d4efc0a79065489c53ed7a6c5ba43c358f603b3d/docs/evidence/v1.1.0/alertmanager.png) · [Read the query results](docs/evidence/v1.1.0/monitoring.json) · [Reproduce monitoring](docs/OBSERVABILITY.md)

### Recovery drills

Swarm restored authenticated HTTPS **16.571 seconds** after the test killed the Traefik container. In a separate drill, a bad deployment paused. The original backend responded **3.542 seconds** after rollback began. The same runner rotated the dashboard secret and restored 500 MySQL rows to an empty volume. Every row matched.

[![Swarm replacement and rollback status, old and new credential responses and restored MySQL hash](docs/evidence/v1.1.0/recovery.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/d4efc0a79065489c53ed7a6c5ba43c358f603b3d/docs/evidence/v1.1.0/recovery.png)

[Inspect timing and hashes](docs/evidence/v1.1.0/recovery.json) · [Read the drill procedure](docs/RECOVERY.md) · [See the Cosign check](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/d4efc0a79065489c53ed7a6c5ba43c358f603b3d/docs/evidence/v1.1.0/signature.png) · [Browse every screenshot](docs/evidence/README.md)

Two disposable single-manager Swarms ran these tests using temporary credentials, loopback, isolated client namespaces and a per-run certificate authority. Both used the released edge image. The lab checks startup and selected application paths. Public ACME, production backups and multi-node failover remain operator checks.

### Application recovery on a fresh machine

After deleting the source WordPress and MySQL volumes, a different hosted VM restored the encrypted checkpoint and passed application checks in **162.496 seconds**. The checkpoint was **52.347 seconds** old: exactly one deliberately added later post was lost. The original administrator login and uploaded file worked, and a new authenticated write survived a database/application restart.

[![Actual terminal showing the fresh-machine restore checks and running services](docs/evidence/fresh-machine/fresh-restore.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/5e30fd7040f7bde86ce79f85cf57875776b8ee18/docs/evidence/fresh-machine/fresh-restore.png)

[Before/after browser screenshots and signed proof](docs/evidence/fresh-machine/README.md) · [Successful two-machine run](https://github.com/AnouarMohamed/traefik-swarm-infra/actions/runs/52309251097) · [Reproduce and interpret the timings](docs/FRESH_MACHINE_RECOVERY.md)

This synthetic lab verifies WordPress/MySQL recovery using v1.1.0 images. GLPI/MySQL is also verified above. Other stateful applications and production backup schedules, retention and key escrow still need equivalent validation.

### Encrypted volume recovery

The cold backup drill stopped catalog writers, captured **20 volumes**, encrypted their archives with restic and restored matching bytes to a fresh directory in **83.475 seconds**. This covers application files, databases and Passbolt GPG/JWT keys. The separate fresh-machine drills above verify WordPress/MySQL and GLPI/MySQL application behavior. The historical GLPI archive used the old wrong mount; it did not prove protection of active GLPI data. Startup for the remaining applications, external secret recovery and durable off-site recovery remain operator checks.

[![Real terminal capture of all 20 matching restored archives](docs/evidence/v1.1.0/volume-recovery.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/d4efc0a79065489c53ed7a6c5ba43c358f603b3d/docs/evidence/v1.1.0/volume-recovery.png)

[Archive recovery report](docs/evidence/v1.1.0/volume-recovery.json) · [Backup procedure](docs/BACKUP_AND_RESTORE.md) · [Review and portfolio assessment](docs/REVIEW.md)

## Signed packages

| Linux amd64 image | GitHub Container Registry | Verified v1.1.0 reference |
| --- | --- | --- |
| [Edge](https://github.com/users/AnouarMohamed/packages/container/package/traefik-swarm-infra%2Fedge) | `ghcr.io/anouarmohamed/traefik-swarm-infra/edge` | [Digest](docs/evidence/v1.1.0/edge.digest.txt) · [Dockerfile](traefik/Dockerfile) |
| [WordPress](https://github.com/users/AnouarMohamed/packages/container/package/traefik-swarm-infra%2Fwordpress) | `ghcr.io/anouarmohamed/traefik-swarm-infra/wordpress` | [Digest](docs/evidence/v1.1.0/wordpress.digest.txt) · [Dockerfile](wordpress-apps/Dockerfile) |
| [Superset](https://github.com/users/AnouarMohamed/packages/container/package/traefik-swarm-infra%2Fsuperset) | `ghcr.io/anouarmohamed/traefik-swarm-infra/superset` | [Digest](docs/evidence/v1.1.0/superset.digest.txt) · [Dockerfile](superset/Dockerfile) |

[Download v1.1.0](https://github.com/AnouarMohamed/traefik-swarm-infra/releases/tag/v1.1.0) for the source, Docker archives, registry digests, Syft SPDX inventories, Trivy reports, the complete upstream scan archive, signatures and original captures. [Verify the release](docs/RELEASE.md) before loading any image. Deploy by digest.

**Security review** · Trivy reported no high or critical findings in the edge. WordPress had 118 high findings and one critical finding in [Debian libxml2](https://security-tracker.debian.org/tracker/CVE-2026-6653), with no fix listed in the scan. Superset had 59 high findings, including six with fixes outside its dependency ranges. Review the [scan results](docs/evidence/README.md#image-signatures) and [Pillow compatibility override](docs/SECURITY.md#superset-dependency-review) before deployment.

## Run the checks

With Docker CLI, Bash and Python 3 available, run these from the checkout. Conftest runs locally or through a pinned container. Cosign 3 verifies signed evidence from v0.4.0 onward.

```bash
scripts/validate.sh
python3 scripts/check_evidence.py --signatures
```

The policy test expects one rejection after publishing port 27017 on a temporary MongoDB template. It fails if that change is accepted. For Gitleaks, Checkov and Trivy, run `scripts/security.sh` on a clean checkout with full Git history. Read the [validation guide](docs/VALIDATION.md) to reproduce the live tests in GitHub Actions.

## Deploy a reviewed version

Start with the [operator guide](docs/OPERATIONS.md) and [secret inventory](docs/SECRETS_AND_VOLUMES.md). Replace the example domains, choose an explicit Docker context, verify the image digests, and provision the networks, volumes and credentials. Deploy the edge and databases before their consumers. Back up existing data before any version change.

## Operator documentation

| Area | References |
| --- | --- |
| Design | [Architecture](docs/ARCHITECTURE.md) · [Decisions](docs/DECISIONS.md) · [Diagram source](docs/diagrams.mmd) · [Nginx and K3s evolution](docs/EVOLUTION_TO_NGINX_AND_K3S.md) |
| Services | [Inventory](docs/SERVICE_INVENTORY.md) · [Dependencies](docs/DEPENDENCIES.md) · [Route catalog](docs/ROUTE_CATALOG.md) · [Traefik labels](docs/LABEL_MODEL.md) |
| Operations | [Monitoring](docs/OBSERVABILITY.md) · [Runbooks](runbooks/README.md) · [Troubleshooting](docs/TROUBLESHOOTING.md) · [Backups and restores](docs/BACKUP_AND_RESTORE.md) |
| Change review | [Releases](docs/RELEASE.md) · [Security](docs/SECURITY.md) · [Change management](docs/CHANGE_MANAGEMENT.md) · [Production readiness](docs/PRODUCTION_READINESS.md) |
