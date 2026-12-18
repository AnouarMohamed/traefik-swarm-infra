# ITO Traefik Swarm Infrastructure

Docker Swarm infrastructure for multi-site WordPress, data services and internal tools. Traefik discovers routes through a restricted Docker API proxy. The release workflow renders every stack, enforces security policies and exercises a real edge on a disposable runner.

## Live Swarm verification

[Workflow runs](https://github.com/AnouarMohamed/traefik-swarm-infra/actions/workflows/release.yml) · [Release downloads and logs](https://github.com/AnouarMohamed/traefik-swarm-infra/releases)

The [smoke test](scripts/smoke.sh) deploys Traefik on a disposable single-node Swarm. It checks HTTP redirect (301), missing and incorrect credentials (401), authenticated access (200), and an unknown host (404). The lab uses localhost, a temporary password and a certificate issued by a per-run lab CA. Public DNS, ACME and the application stacks are outside this test.

[View the screenshots and raw evidence](docs/evidence/README.md)

[![Traefik 3 HTTP dashboard](docs/evidence/v0.2.0/dashboard.png)](docs/evidence/v0.2.0/dashboard.png)

[![Traefik HTTP routers on the v0.2.0 runner](docs/evidence/v0.2.0/routers.png)](docs/evidence/v0.2.0/routers.png)

## Monitoring evidence

In [run 50326198533](https://github.com/AnouarMohamed/traefik-swarm-infra/actions/runs/50326198533), the test generated a burst of invalid and anonymous requests. Prometheus counted 100 HTTPS requests and 28 challenges. Loki returned the same 28 HTTP 401 records. The 4.7 ms p95 describes this loopback run only.

[![Grafana charts for request rate, p95 latency, CPU and memory during the test](docs/evidence/v0.3.0/grafana.png)](docs/evidence/v0.3.0/grafana.png)

[Open the Loki logs](docs/evidence/v0.3.0/loki.png) · [See the firing alert](docs/evidence/v0.3.0/alertmanager.png) · [Read the measured values](docs/evidence/v0.3.0/monitoring.json) · [Reproduce the lab](docs/OBSERVABILITY.md)

## Contents

- `traefik/` - Traefik reverse proxy stack, ACME TLS, dashboard route, middlewares.
- `portainer/` - Portainer CE and Swarm agent stack.
- `monitoring/` - Prometheus, Grafana, Loki, Alloy, Alertmanager and exporters.
- `jenkins/` - Jenkins service stack.
- `glpi/` - GLPI stack.
- `passbolt/` - Passbolt and MariaDB stack using Docker secrets.
- `superset/` - Superset custom image and stack template.
- `mongo/` - MongoDB and Mongo Express stack using Docker secrets.
- `mysql-stack/` - Production MySQL and phpMyAdmin stack.
- `mysql-dev/` - Development MySQL and phpMyAdmin stack.
- `wordpress-apps/` - Shared WordPress image and per-site stack files.
- `cleanup/` - Manual preview and opt-in cleanup of labelled dangling images.

## Verify locally

Run `scripts/validate.sh` with Docker CLI and Conftest, or allow it to run the pinned Conftest image locally. The script renders all stack templates in a temporary directory and expects an intentionally exposed MongoDB service to be rejected. Run `scripts/security.sh` from a clean checkout with Docker for history, Dockerfile and configuration scanning.

## Deploy

Start with the [operator guide](docs/OPERATIONS.md) and [secret inventory](docs/SECRETS_AND_VOLUMES.md). Set your own hostnames, Docker context and image digests. Deploy Traefik, then databases, then their consumers. The Portainer stack is optional. Existing installations need a backup and migration review before moving to the new image versions.

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Operations](docs/OPERATIONS.md)
- [Security](docs/SECURITY.md)
- [Service Inventory](docs/SERVICE_INVENTORY.md)
- [Evolution To Nginx And K3s](docs/EVOLUTION_TO_NGINX_AND_K3S.md)
- [Architecture Decisions](docs/DECISIONS.md)
- [Dependency Map](docs/DEPENDENCIES.md)
- [Traefik Label Model](docs/LABEL_MODEL.md)
- [Route Catalog](docs/ROUTE_CATALOG.md)
- [Secrets And Volumes](docs/SECRETS_AND_VOLUMES.md)
- [Change Management](docs/CHANGE_MANAGEMENT.md)
- [Observability](docs/OBSERVABILITY.md)
- [Recovery drills and timing boundaries](docs/RECOVERY.md)
- [Backup And Restore](docs/BACKUP_AND_RESTORE.md)
- [Production Readiness](docs/PRODUCTION_READINESS.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)
- [Validation Guide](docs/VALIDATION.md)
- [Releases](docs/RELEASE.md)
- [Diagram Source](docs/diagrams.mmd)
- [Runbooks](runbooks/README.md)
