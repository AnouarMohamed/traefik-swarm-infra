# Swarm architecture

Traefik is the only service that publishes application traffic to the host. It receives HTTP on port 80, redirects to HTTPS on 443 and selects a backend using labels on Swarm services. The dashboard and metrics use internal Traefik services.

```mermaid
flowchart TB
  Users[HTTPS clients] -->|80 and 443| Edge[Traefik]
  Edge -->|per-backend encrypted overlays| Apps[Application services]
  Apps -->|Private overlays| DB[Databases]
  DB --> Data[(Data volumes)]
  Edge -.->|Discovery reads| Proxy[HAProxy]
  Proxy -.->|Unix socket| Manager[Swarm manager]
  Manager -.->|Schedules| Apps
  Edge -->|Production ACME| Certs[(Certificate volume)]
  Edge -->|JSON access logs| Alloy
  Alloy --> Loki
  Prom[Prometheus] -->|Internal metrics| Edge
  Prom --> Alert[Alertmanager]
  Grafana --> Prom
  Grafana --> Loki
```

## Request path

1. Swarm maps the public ports to 8080 and 8443 on [the non-root edge](../traefik/Dockerfile). The runtime has a read-only root filesystem and drops all Linux capabilities.
2. The [edge configuration](../traefik/traefik.stack.yml) defines shared middleware. Public DNS and the ACME resolver are operator concerns. In CI, a per-run CA issues a certificate for loopback and temporary test names.
3. [Application labels](LABEL_MODEL.md) define the hostname, entry point, middleware and backend port. A dedicated encrypted `edge-*` overlay carries traffic to each routed application; `traefik.swarm.network` selects it. See the [route catalog](ROUTE_CATALOG.md) for hostnames and ports.
4. Database services stay off that overlay. They use networks shared with their clients. A separate account and schema per WordPress site limit database access even though the clients share the same MySQL overlay.

## Discovery and management

Traefik reads service metadata through an [HAProxy allowlist](../traefik/docker-api.cfg). The proxy runs on a manager and is isolated on an internal encrypted overlay. It has a read-only bind to the Docker socket. The proxy's method and path rules enforce the API restriction. The bind flag alone cannot prevent API writes.

Portainer is optional. A separate [agent overlay](../portainer/portainer-agent-stack.yml) links the server to administrative agents on labelled nodes. This grants broad management capabilities. Review [the management boundary](OPERATIONS.md#restricted-management) before opting in.

## State and monitoring

Local named volumes preserve state across task replacement on a node. They do not follow a task to another machine. Pin stateful workloads to appropriate nodes or provision storage with the required recovery properties. Back up keys with their dependent data and rehearse the [restore procedure](BACKUP_AND_RESTORE.md).

The [monitoring profile](OBSERVABILITY.md) runs on the edge manager. Prometheus reaches an unpublished metrics endpoint. Alloy tails the access-log volume. Grafana reads Prometheus and Loki. Alertmanager and the operator interfaces bind to loopback. One manager is sufficient for this lab, and remains a single point of failure.

## Release path

The [workflow](../.github/workflows/release.yml) separates read-only verification from publishing. Branches can build, scan and test. Release tags can promote tested images by digest, sign them and publish a signed checksum list binding the archives, reports and captures. See [release verification](RELEASE.md) and the [evidence gallery](evidence/README.md).
