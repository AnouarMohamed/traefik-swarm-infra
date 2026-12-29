# Production readiness

Treat this as a tested single-manager reference. A passing [workflow](VALIDATION.md) shows how a newly provisioned runner behaved. It cannot establish the state of your domains, machines, credentials or backups.

| Area | Repository evidence | What to establish on the target system |
| --- | --- | --- |
| Routing | Swarm service labels, rendered policy checks, HTTPS probes | Own the DNS names, review public routes and test an actual transaction on each service. |
| TLS | Local CA, name validation and negative hostname test | Check public ACME issuance, renewal, expiry alert delivery and a protected backup of `acme.json`. |
| Manager access | Restricted discovery API with denied secrets, container listing and write probes | Restrict host access and monitor the socket holders. Keep Portainer off until its management boundary is verified. |
| Authentication | Positive and negative password probes, versioned secret rotation | Require unique operator accounts, private access or SSO and MFA for sensitive applications. Confirm trusted source addresses through the actual external load balancer and host-published edge. |
| Supply chain | Image IDs, SPDX inventories, Trivy reports and signed release digests | Review the exact digest's remaining findings, upstream support and driver requirements. Mirror and rescan when necessary. |
| Recovery | Edge replacement, rollback, a 500-row MySQL restore, 20 byte-matching cold archives, and [fresh-machine WordPress/MySQL recovery](evidence/fresh-machine/README.md) in 162.496 seconds with a 52.347-second checkpoint window; [GLPI/MySQL](evidence/glpi-recovery/README.md) in 193.856 seconds with a 46.854-second window | Extend functional restores to every stateful application using durable off-node backups and protected keys. Measure data loss and recovery time against production objectives. |
| Capacity | Local traffic, latency and resource samples | Load-test representative operations and set resource budgets, log rotation and storage alerts. |
| Availability | One running task per service in the lab | Plan for manager quorum, regional failure and data placement. Task restart alone does not cover loss of a node or disk. |
| Observability | Local metrics, logs, firing webhook delivery and a redirect probe | Add owned HTTPS targets and route a test alert to the on-call team. The reference receiver does not send notifications. |

## Before changing an existing installation

1. Inventory volumes, database versions, account names and key dependencies. Preserve the old image digests and configuration.
2. Restore a private copy to a separate environment. Review vendor migrations before changing database versions or metadata encryption keys.
3. Test the desired routes, including blocked clients, session handling, uploads, login, database permissions and persistent state after task replacement.
4. Agree on a rollback point with the service owner. A service rollback cannot reverse a database migration.
5. Record the release digest, verified backups and time of the last successful restore. Keep sensitive records outside the repository.

See [security boundaries](SECURITY.md), [recovery drills](RECOVERY.md), [backups](BACKUP_AND_RESTORE.md) and [operating instructions](OPERATIONS.md).
