# Swarm evidence

Each screenshot opens at full size. The linked workflow shows which commit and runner produced it.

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
