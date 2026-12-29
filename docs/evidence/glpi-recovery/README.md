# GLPI recovery: real application proof

[Successful two-machine run](https://github.com/AnouarMohamed/traefik-swarm-infra/actions/runs/52550485952) · [Recovery and migration procedure](../../GLPI_RECOVERY.md) · [Report](fresh-restore.json) · [Signed checksums](FRESH_RESTORE_SHA256SUMS)

These 14 original assets were captured on 29 December 2026 from commit `2a5d606d977b42e81266821625acdb5f1f03da7c`. Both source volumes were deleted before recovery on a different VM. The reports record distinct VM UUIDs, boot IDs and Swarm IDs, with identical pinned image IDs. The OS machine ID happens to be shared by the hosted image; it is not used as a unique VM identifier.

| Verified behavior | Result |
| --- | --- |
| Recovery time | **193.856 seconds**, including queueing, transfer and destination setup |
| Checkpoint age at loss | **46.854 seconds**, one deliberately excluded ticket lost |
| Original access | Administrator login succeeded through API and browser |
| Ticket and attachment | Original content, document association and downloaded SHA-256 matched |
| New authenticated write | HTTP 201; new ticket persisted after GLPI/MySQL restart |
| Restore safety | Existing-volume overwrite refused |

## After recovery and restart

The original ticket and attachment remain accessible to the original administrator.

[![Restored GLPI ticket with its original attachment after restart](restarted-glpi-ticket.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/989125abdbb030bb801a3e533c224fe89b1f876e/docs/evidence/glpi-recovery/restarted-glpi-ticket.png)

The original ticket and a new authenticated ticket survive restart.

[![GLPI ticket list after restart](restarted-glpi-tickets.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/989125abdbb030bb801a3e533c224fe89b1f876e/docs/evidence/glpi-recovery/restarted-glpi-tickets.png)

## Source before loss

The second ticket is deliberately outside the encrypted checkpoint.

[![Source GLPI ticket list](source-glpi-tickets.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/989125abdbb030bb801a3e533c224fe89b1f876e/docs/evidence/glpi-recovery/source-glpi-tickets.png)

[![Source GLPI ticket and attachment](source-glpi-ticket.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/989125abdbb030bb801a3e533c224fe89b1f876e/docs/evidence/glpi-recovery/source-glpi-ticket.png)

## Immediately after recovery

[![Recovered GLPI ticket list](restored-glpi-tickets.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/989125abdbb030bb801a3e533c224fe89b1f876e/docs/evidence/glpi-recovery/restored-glpi-tickets.png)

[![Recovered GLPI ticket and attachment](restored-glpi-ticket.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/989125abdbb030bb801a3e533c224fe89b1f876e/docs/evidence/glpi-recovery/restored-glpi-ticket.png)

## Executed checks

[![Actual terminal showing GLPI restore checks and measured recovery time](fresh-restore.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/989125abdbb030bb801a3e533c224fe89b1f876e/docs/evidence/glpi-recovery/fresh-restore.png)

[Source report](fresh-source.json) · [Raw destination checks](fresh-restore.txt) · [Signature bundle](FRESH_RESTORE_SHA256SUMS.sigstore.json)

Verify from the repository root with `python3 scripts/check_evidence.py --signatures`. Cosign must accept the exact `glpi-recovery.yml@refs/heads/verify/recovery/glpi` workflow identity. Every original file is covered by the signed checksums; this explanatory README is separate.

Scope: synthetic GLPI/MySQL state on disposable single-manager VMs with local TLS. These measurements are not production SLAs. Production schedules, off-site retention, key escrow, plugin behavior, external authentication and email delivery remain unverified.
