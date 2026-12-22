# Host publication and source isolation

[Successful application and recovery run](https://github.com/AnouarMohamed/traefik-swarm-infra/actions/runs/50475713686) tested commit ec03679fbb5820b5737756b6fcc3378c439ee6c9. These original CI artifacts have local checksums and are not signed release evidence.

Portainer and Mongo Express allow 198.18.0.2 and deny 198.18.0.3 from a separate network namespace. Both clients reach the same host interface with the same allowlist. Mongo Express still challenges anonymous requests. Portainer's public status endpoint does not prove access to its administrative API.

[![Source address controls and application results](applications.png)](applications.png)

[Raw responses](applications.txt) · [Machine-readable report](applications.json) · [TLS and socket isolation](integration-smoke.log)

All 21 services run with CPU and memory limits. Every WordPress router includes rate limiting. All 30 cross-site schema selections fail.

[![Running service catalog](services.png)](services.png)

[![Traefik dashboard](catalog-dashboard.png)](catalog-dashboard.png)

[![Router list](catalog-routers.png)](catalog-routers.png)

The separate database overlays reduce database-network sharing. The shared edge overlay remains a lateral-access boundary to address. This test does not establish behavior through an external load balancer or multi-node availability.
