# Observing the edge

This monitoring profile runs with Docker Compose on the Linux manager that hosts Traefik's access-log volume. It assumes a single manager and a local Docker engine. The [edge stack](../traefik/traefik.stack.yml) creates the attachable, internal `traefik_telemetry` overlay. Its metrics entry point listens on 9101 with an allowlist limited to `172.30.254.0/24`. The port is unpublished. Check subnet conflicts before installation. If the subnet changes, update the network, allowlist and [policy](../policy/swarm.rego) together.

```mermaid
flowchart LR
  Edge[Traefik] -->|JSON access log| Alloy
  Alloy --> Loki
  Prom[Prometheus] -->|metrics| Edge
  Prom --> Node[Node Exporter]
  Prom --> cAdvisor
  Prom --> Probe[Blackbox Exporter]
  Probe -->|redirect check| Edge
  Prom -->|firing alerts| Alertmanager
  Grafana --> Prom
  Grafana --> Loki
```

## Start on the edge host

Deploy the edge as `traefik` first. Supply an absolute path outside the checkout to a Grafana admin password. A local Compose file secret is a bind mount. The container's UID 472 must be able to read it. The example creates a private directory, then makes only the mounted file readable to the container.

```bash
install -d -m 700 "$HOME/.config/ito-monitoring"
export GRAFANA_PASSWORD_FILE="$HOME/.config/ito-monitoring/grafana-password"
if [ ! -e "$GRAFANA_PASSWORD_FILE" ]; then
  openssl rand -hex 24 > "$GRAFANA_PASSWORD_FILE"
  chmod 0444 "$GRAFANA_PASSWORD_FILE"
fi
docker compose -f monitoring/compose.yml config -q
docker compose -f monitoring/compose.yml up -d
docker compose -f monitoring/compose.yml ps
```

Open [Grafana](http://127.0.0.1:3000/d/swarm-edge/swarm), [access logs](http://127.0.0.1:3000/d/swarm-access/swarm), [Prometheus targets](http://127.0.0.1:9090/targets) and [Alertmanager](http://127.0.0.1:9093). Grafana reads its bootstrap password when creating a new database. Rotate an existing admin password through Grafana. Use SSH forwarding for a remote manager. The UIs bind only to loopback. Keep the internal Loki endpoint private.

## Signals and limitations

| Signal | Source | Interpretation |
| --- | --- | --- |
| Request rate, p95 latency and 401 count | Traefik histograms and counters | Stats reset on restart. Challenges include anonymous traffic, so the count alone cannot identify a password attack. |
| Host CPU and container memory | Node Exporter and cAdvisor | Read-only Linux procfs and sysfs mounts. cAdvisor uses host cgroups without a Docker socket. |
| HTTP availability | Blackbox Exporter | The internal probe requires HTTP 301 and an HTTPS Location header. It does not validate a public certificate. |
| Certificate expiry | Optional HTTPS targets | Add owned endpoints to [public-targets.yml](../monitoring/prometheus/public-targets.yml) for certificate checks. The shipped list is empty. |
| Access records | Traefik → Alloy → Loki | Headers, usernames and request paths are dropped. Client addresses may still be present. |

The [rules](../monitoring/prometheus/alerts.yml) alert on edge or exporter loss, 401 bursts and certificate expiry within 14 days. The [local receiver](../monitoring/alertmanager.yml) records alerts without external delivery. Configure an operator-owned route before depending on it for paging. Set `ALERTMANAGER_CONFIG` to an absolute path to your private Alertmanager configuration before starting Compose; keep webhook credentials outside Git. The CI override proves a firing alert reaches a temporary webhook and records `webhook_delivered: true`. Confirm receipt at your own destination before relying on notifications.

The [lab test](../scripts/monitoring.py) makes 84 requests in three phases (normal, mixed, normal) against a temporary localhost dashboard. It verifies real response codes, queries the Prometheus and Loki APIs, requires an active alert and only then takes browser screenshots. [See the evidence](evidence/README.md).

Prometheus uses a seven-day or 2 GB limit. Loki uses seven days of retention on a local volume. Rotate the source access log separately and monitor volume usage. Preserve the data volumes when stopping the profile with `docker compose -f monitoring/compose.yml down`.
