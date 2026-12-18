# Production Readiness

## Position

The Traefik Swarm repo is a valid first-phase infrastructure. Production readiness depends on operational controls around the stacks.

## Matrix

| Area | Current repo | Production expectation |
| --- | --- | --- |
| edge routing | Traefik labels | route inventory and label review |
| TLS | Traefik ACME resolver | expiry alerts and ACME storage backup |
| secrets | `.env` and Docker secrets | documented rotation and ownership |
| state | Docker volumes | off-node backups and restore drills |
| logs | Traefik log volume | central logging and retention |
| dashboard | basic auth | VPN/IP restriction recommended |
| deployment | per-folder scripts | controlled release process |
| validation | CI policy and edge smoke tests | synthetic route checks |
| migration | documented evolution | Nginx/K3s path maintained |

## High-Priority Improvements

- create a route owner list.
- alert on certificate expiry.
- back up `letsencrypt` volume.
- back up all stateful service data.
- restrict dashboard and admin tools.
- rotate access logs and set a disk budget.
- validate Docker secrets before stack deploy.
- document exact restore procedure per stateful app.

## Production Gate For New Services

Do not expose a new service until:

1. DNS is correct.
2. route labels are complete.
3. middleware is selected.
4. service is attached to `traefik-net`.
5. secrets exist.
6. volumes exist.
7. health is validated.
8. backup owner is known if stateful.

## When To Move Beyond This Phase

Move toward Nginx or K3s when:

- route audit becomes too difficult.
- Git-based desired state becomes important.
- namespaces/RBAC/policies are needed.
- platform onboarding requires stronger standards.
- the team needs Kubernetes experience for GKE or other managed platforms.

