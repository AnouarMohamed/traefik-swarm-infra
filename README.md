# ITO Traefik Swarm Infrastructure

This repository contains the first infrastructure phase for ITO: Docker Swarm application stacks exposed through Traefik.

It is intended as a presentation-ready and sanitized infrastructure reference. Secrets are not committed. Runtime credentials must be supplied through Docker secrets or local `.env` files.

## Live Swarm verification

[Workflow runs](https://github.com/AnouarMohamed/traefik-swarm-infra/actions/workflows/release.yml) · [Release downloads and logs](https://github.com/AnouarMohamed/traefik-swarm-infra/releases)

The [smoke test](scripts/smoke.sh) deploys Traefik on a disposable single-node Swarm. It checks HTTP redirect (301), missing and incorrect credentials (401), authenticated access (200), and an unknown host (404). Playwright captures the dashboard and router list from that service. The lab uses localhost, a temporary password and a default TLS certificate. Public DNS, ACME and the application stacks are outside this test.

[View the screenshots and raw evidence](docs/evidence/README.md)

[![Traefik HTTP routers on the v0.1.0 runner](docs/evidence/v0.1.0/routers.png)](docs/evidence/v0.1.0/routers.png)

## Contents

- `traefik/` - Traefik reverse proxy stack, ACME TLS, dashboard route, middlewares.
- `portainer/` - Portainer CE and Swarm agent stack.
- `jenkins/` - Jenkins service stack.
- `glpi/` - GLPI stack.
- `passbolt/` - Passbolt and MariaDB stack using Docker secrets.
- `superset/` - Superset custom image and stack template.
- `mongo/` - MongoDB and Mongo Express stack using Docker secrets.
- `mysql-stack/` - Production MySQL and phpMyAdmin stack.
- `mysql-dev/` - Development MySQL and phpMyAdmin stack.
- `wordpress-apps/` - Shared WordPress image and per-site stack files.
- `cleanup/` - Docker cleanup helper stack.

## Security Notes

- Real `.env` files are ignored.
- Docker secrets are referenced by name only.
- Traefik Basic Auth users are injected through `TRAEFIK_AUTH_USERS`.
- ACME account data such as `acme.json` is ignored.

## Minimal Setup

Create the Swarm network once:

```bash
docker network create --driver overlay --attachable traefik-net
```

Create required external volumes and Docker secrets before deploying stacks that reference them.

Copy the example environment file:

```bash
cp .env.example .env
```

Generate the Traefik Basic Auth value:

```bash
docker run --rm httpd:2.4 htpasswd -nbB admin 'change-me'
```

Paste the generated value into `TRAEFIK_AUTH_USERS` in `.env`.

## Deploy Order

1. `traefik/`
2. data services: `mysql-stack/`, `mysql-dev/`, `mongo/`, `passbolt/`
3. applications: `portainer/`, `jenkins/`, `glpi/`, `superset/`, `wordpress-apps/*`
4. `cleanup/`

Each service folder keeps its own deployment script and stack file.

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
- [Backup And Restore](docs/BACKUP_AND_RESTORE.md)
- [Production Readiness](docs/PRODUCTION_READINESS.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)
- [Validation Guide](docs/VALIDATION.md)
- [Releases](docs/RELEASE.md)
- [Diagram Source](docs/diagrams.mmd)
- [Runbooks](runbooks/README.md)
