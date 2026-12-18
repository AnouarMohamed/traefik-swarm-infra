# Swarm incident runbooks

Set `CTX` to the intended manager context. Set `TRAEFIK_HOST`, `STACK` and `SERVICE` to the deployment you operate. Use [the lab drills](../docs/RECOVERY.md) to understand the fault and recovery signals. Only the disposable CI cluster is a target for fault injection.

## 1. Edge unavailable

```bash
docker --context "$CTX" node ls
docker --context "$CTX" stack services traefik
docker --context "$CTX" service ps --no-trunc traefik_RP
docker --context "$CTX" service logs --tail 100 traefik_RP
docker --context "$CTX" service logs --tail 50 traefik_docker-api
```

Check manager availability, port conflicts on 80 and 443, the selected htpasswd secret, and the ACME and log volumes. Verify the HAProxy configuration and the discovery network if the Swarm provider cannot list services. Keep the Docker socket off the edge. Confirm the restored edge returns 401 anonymously and 200 with a valid user.

## 2. Missing or unhealthy route

```bash
docker --context "$CTX" stack ps "$STACK"
docker --context "$CTX" service inspect "$SERVICE" --format '{{json .Spec.Labels}}'
docker --context "$CTX" service inspect "$SERVICE" --format '{{json .Spec.TaskTemplate.Networks}}'
docker --context "$CTX" service ps --no-trunc "$SERVICE"
```

Compare the service to the [route catalog](../docs/ROUTE_CATALOG.md). Check `traefik.enable`, hostname, router name, middleware, TLS, load balancer port and `traefik-net`. A 404 can indicate no matching router. A 502 or 503 can indicate a missing or unreachable backend. If the overlay is missing, recreate it with `docker --context "$CTX" network create --driver overlay traefik-net` after verifying there are no connected workloads. Reconcile the affected stacks.

## 3. Unexpected authentication or alert

Check the [monitoring profile](../docs/OBSERVABILITY.md). Compare request rate, 401 events and redirect probe health. Review Loki for the time window and confirm which route generated the challenges. Test one permitted and one denied client. Confirm the source address seen by Traefik before changing an allowlist. Use [versioned rotation](../docs/SECRETS_AND_VOLUMES.md#provisioning-and-rotation) for a compromised credential. Keep real addresses, passwords and account identifiers out of GitHub issues.

## 4. Certificate failure

```bash
docker --context "$CTX" service logs --tail 300 traefik_RP 2>&1 | grep -Ei 'acme|certificate|challenge|error'
curl --head "https://$TRAEFIK_HOST/dashboard/"
```

Verify DNS and TCP 443 reach the right edge for the TLS challenge. Check `leresolver`, the contact email, the account's issuance limits and write access for UID 65532. Preserve the current ACME volume before restoring a trusted backup to a separate volume. Keep the private file at mode 0600, validate its ownership and ensure a single writer. Do not log its contents. Verify the served certificate chain, name and expiry without skipping TLS validation.

## 5. Broken update

```bash
docker --context "$CTX" service inspect "$SERVICE" --format '{{json .UpdateStatus}}'
docker --context "$CTX" service ps --no-trunc "$SERVICE"
```

Compare the previous and current image digests, mounted secret names, configuration versions and storage requirements. If the previous version is compatible with the current data and still has its dependencies, run `docker --context "$CTX" service rollback "$SERVICE"`. Check for `rollback_completed` and test the actual route. Reconcile the stack template in Git before the next deployment. For an incompatible schema, follow the [restore procedure](../docs/BACKUP_AND_RESTORE.md) on a separate instance.

## 6. Disable a public route

Change the affected service's deployment label to `traefik.enable=false`. Review and redeploy that stack with `./deploy.sh "$CTX"` from its own directory. Confirm the route disappears from the protected dashboard, the old hostname cannot access the backend, and unrelated routes remain healthy. Disabling discovery leaves the service running on its internal networks.
