# Traefik on Docker Swarm

This repository runs six WordPress sites, MySQL, MongoDB, Superset, Passbolt, GLPI, Jenkins and Portainer behind a single Traefik edge. The edge runs without root privileges. A restricted HAProxy service gives it read access to Swarm discovery data.

[Evidence gallery](docs/evidence/README.md) · [Workflow runs](https://github.com/AnouarMohamed/traefik-swarm-infra/actions/workflows/release.yml) · [Release downloads](https://github.com/AnouarMohamed/traefik-swarm-infra/releases) · [Verification guide](docs/RELEASE.md) · [Architecture](docs/ARCHITECTURE.md)

## What ran

[Run 50334276670](https://github.com/AnouarMohamed/traefik-swarm-infra/actions/runs/50334276670) deployed **15 stacks and 21 services** on a disposable manager. Traefik served **15 HTTPS routes**. Each WordPress account queried its own database and received MySQL error 1044 on all five other schemas. The test required **30 denials**. Portainer and Mongo Express both returned 403 before the client entered the allowlist.

A separate Swarm handled failure testing. Both labs use temporary credentials, loopback and a local certificate authority. The [catalog probes](scripts/applications.py) check actual application responses. They do not exercise public ACME, production data or multi-node availability.

### Recovery after a failed deployment

In [v0.5.0](docs/evidence/v0.5.0/recovery.json) a killed Traefik task began serving authenticated requests again in 15.845 seconds on a replacement container. A bad application update paused and a rollback restored HTTP in 3.543 seconds. The same run rotated a dashboard secret and restored 500 rows to a fresh MySQL volume.

[![Live services, rollback state, old and new credential responses, and MySQL row comparison](docs/evidence/v0.5.0/recovery.png)](docs/evidence/v0.5.0/recovery.png)

[Read the transcript](docs/evidence/v0.5.0/recovery.txt) · [See how timings are measured](docs/RECOVERY.md) · [Inspect the MongoDB policy rejection](docs/evidence/v0.5.0/policy.png) · [Verify the image signature](docs/evidence/v0.5.0/signature.png)

### Metrics, logs and alerting

In [v0.3.0](docs/evidence/v0.3.0/monitoring.json) the test generated a burst of authentication challenges. Prometheus counted 100 HTTPS requests and 28 challenges. Loki returned the same 28 HTTP 401 records. The 4.7 ms p95 describes this loopback run only.

[![Grafana charts for request rate, p95 latency, CPU and memory during the test](docs/evidence/v0.3.0/grafana.png)](docs/evidence/v0.3.0/grafana.png)

[Open the Loki logs](docs/evidence/v0.3.0/loki.png) · [See the firing alert](docs/evidence/v0.3.0/alertmanager.png) · [Reproduce the lab](docs/OBSERVABILITY.md)

### Protected dashboard

The [HTTPS probes](docs/evidence/v0.5.0/smoke.log) cover a redirect, anonymous and invalid credentials, authenticated access, a missing host and an invalid TLS hostname. The Docker discovery proxy permits service listing and rejects secret reads, container listing and writes.

[![Traefik dashboard from the v0.2.0 edge test](docs/evidence/v0.2.0/dashboard.png)](docs/evidence/v0.2.0/dashboard.png)

## Signed packages

| Linux amd64 image | GitHub Container Registry | Source |
| --- | --- | --- |
| [Edge](https://github.com/users/AnouarMohamed/packages/container/package/traefik-swarm-infra%2Fedge) | `ghcr.io/anouarmohamed/traefik-swarm-infra/edge` | [Traefik Dockerfile](traefik/Dockerfile) |
| [WordPress](https://github.com/users/AnouarMohamed/packages/container/package/traefik-swarm-infra%2Fwordpress) | `ghcr.io/anouarmohamed/traefik-swarm-infra/wordpress` | [WordPress Dockerfile](wordpress-apps/Dockerfile) |
| [Superset](https://github.com/users/AnouarMohamed/packages/container/package/traefik-swarm-infra%2Fsuperset) | `ghcr.io/anouarmohamed/traefik-swarm-infra/superset` | [Superset Dockerfile](superset/Dockerfile) |

[Download the release](https://github.com/AnouarMohamed/traefik-swarm-infra/releases/latest) for the source, Docker archives, registry digests, Syft SPDX inventories, Trivy reports, signatures and original captures. [Verify the release](docs/RELEASE.md) before loading any image. Deploy by digest.

**Security review** · The WordPress scan flagged [CVE-2026-6653 in libxml2](https://security-tracker.debian.org/tracker/CVE-2026-6653) without a fixed Debian version. Superset uses one documented [Pillow compatibility override](docs/SECURITY.md#superset-dependency-review). Review the remaining high findings and upstream constraints before deployment.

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
