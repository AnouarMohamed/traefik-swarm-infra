# Recovery drills

A [one-day lab certificate](../scripts/lab-tls.sh) covers loopback and temporary `*.swarm.test` hostnames. Each run issues it with a fresh CA and supplies the leaf private key through a Swarm secret. The probes verify the issuer and hostname, including a deliberate wrong-host rejection. The screenshot browser pins the same public key. No public DNS or ACME is involved.

The [runner script](../scripts/drills.py) checks both the GitHub-hosted environment and the Swarm ID recorded by the [smoke job](../scripts/smoke.sh). It runs after collecting the monitoring baseline. A failure in any assertion blocks publication. Never run the incident generator on an operator cluster.

| Drill | Fault or action | Success criterion | Timing boundary |
| --- | --- | --- | --- |
| Edge task loss | Kill the serving Traefik container | A request fails, the task ID changes, and authenticated HTTPS works on the replacement | Kill request to first successful authenticated response |
| Secret rotation | Replace the mounted htpasswd secret with a new version at the same path | The new password returns 200 and the previous one returns 401 | Secret creation through both response checks |
| Bad rollout | Start a known-good HTTP backend, then update it with an invalid argument | Swarm pauses the update, the route fails, rollback restores the expected body and Swarm reports `rollback_completed` | Full fault to confirmation plus a separate rollback-to-HTTP duration |
| MySQL recovery | Seed 500 randomized rows, [dump one database](../scripts/mysql-backup.sh) and restore into a second empty instance | Distinct containers and data volumes, all ordered rows equal, SHA-256 recorded | Decompression and import through the final comparison, excluding database provisioning and dump creation |

Times are observations from a disposable Linux runner. Half-second polling and image availability affect the results. They are not production recovery objectives. A zero HTTP code means the client could not obtain a response.

## Investigate failures

1. Inspect the failing run's service list, `smoke.log` and `recovery.txt`. Identify the last passed assertion.
2. For a lost task, inspect `docker service ps --no-trunc traefik_RP` and the [edge logs](TROUBLESHOOTING.md). Check that the proxy and mounted volumes remain reachable on the replacement node.
3. For an update, inspect `docker service inspect SERVICE --format '{{json .UpdateStatus}}'`. If a service change broke traffic, check rollback compatibility before `docker service rollback SERVICE`. Verify the application response as well as Swarm's status.
4. For a credential failure, keep both versions available until consumers have switched. Test both positive and negative access. See [secret rotation](SECRETS_AND_VOLUMES.md).
5. For a restore mismatch, leave the original database in service. Preserve the dump, server version and hashes privately. Investigate character sets, consistency and transaction boundaries before attempting another restore to a fresh volume.

The job publishes only the results and identifiers for the temporary resources. Neither the dump nor the login material is a release asset. See [backup scope](BACKUP_AND_RESTORE.md) for the state this drill does not cover.
