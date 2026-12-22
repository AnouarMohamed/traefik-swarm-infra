# Dependency Map

## Platform Dependencies

| Dependency | Purpose | Failure impact |
| --- | --- | --- |
| Docker Swarm | schedules stacks and services | no stack deployment or service reconciliation |
| manager node | runs stack commands and Traefik placement | deployment and edge control fail |
| `edge-*` | separate encrypted overlays for public routes | routers cannot reach services |
| ports 80 and 443 | public HTTP/S entrypoints | no public access or ACME challenge |
| Docker socket | HAProxy filters Swarm discovery requests | route discovery fails |
| `letsencrypt` volume | stores Traefik ACME account and certificates | certificate loss or reissuance required |
| `traefik-logs` volume | stores Traefik logs | weak incident investigation |
| `.env` | non-secret runtime settings | WordPress database settings may be missing |

## Service Dependencies

| Service group | Depends on | Notes |
| --- | --- | --- |
| Traefik | discovery proxy, per-backend overlays, ACME volume, htpasswd secret | must start before public routes work |
| Portainer | agent, Docker/Swarm access, data volume | operational UI |
| MySQL production/dev | secrets, persistent volumes | foundational data layer |
| Mongo | secrets, persistent volumes | Mongo Express depends on MongoDB |
| Passbolt | MariaDB, secrets, keys, persistent volumes | high sensitivity |
| Superset | custom image, runtime secret, metadata persistence | BI dashboards depend on secret key |
| Jenkins | persistent home volume | CI/CD state in volume |
| GLPI | persistent files and database strategy | stateful business app |
| WordPress apps | per-site env, volumes, database | shared image pattern |
| Cleanup | Docker engine access | manual preview, then optional prune |

## Critical Path For A Public Request

```text
DNS -> port 443 -> Traefik -> Swarm provider labels -> router -> middleware -> service load balancer -> Swarm task
```

## Critical Path For ACME

```text
DNS -> public entrypoint -> Traefik ACME resolver -> Let's Encrypt -> /letsencrypt/acme.json
```

## Dependency Checks

```bash
docker node ls
docker network inspect traefik-net
docker volume inspect letsencrypt
docker volume inspect traefik-logs
docker service ls
docker service ps traefik_RP
```

Check whether a service is attached to the edge network:

```bash
docker service inspect <stack>_<service> \
  --format '{{json .Spec.TaskTemplate.Networks}}'
```

Check labels:

```bash
docker service inspect <stack>_<service> \
  --format '{{json .Spec.Labels}}'
```

