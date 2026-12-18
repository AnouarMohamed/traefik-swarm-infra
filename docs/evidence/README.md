# Swarm evidence

Each screenshot opens at full size. The linked workflow shows which commit and runner produced it.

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
