# Fresh-machine WordPress and MySQL recovery

[Successful two-machine run](https://github.com/AnouarMohamed/traefik-swarm-infra/actions/runs/52309251097) · [Procedure and timing definitions](../../FRESH_MACHINE_RECOVERY.md) · [Signed checksums](FRESH_RESTORE_SHA256SUMS) · [Signature bundle](FRESH_RESTORE_SHA256SUMS.sigstore.json)

Captured on 28 December 2026 from commit `3fa2f3b626fc430dc2c9baef165fff61a8b3d638`. These nine original assets are unchanged from the signed workflow artifact. The screenshots show a real WordPress administrator session and an actual terminal.

| Check | Observed result |
| --- | --- |
| Source loss | Both original application volumes deleted; source endpoint unavailable |
| Destination | Different machine and Swarm identities; same pinned application images |
| Recovery time | **162.496 seconds**, including transfer, queueing, provisioning and application checks |
| Checkpoint age at loss | **52.347 seconds**; exactly one deliberately excluded post lost |
| Existing state | Protected post and byte-identical uploaded file restored |
| Authentication and writes | Original administrator login; authenticated write returned HTTP 201 |
| Persistence | Original and new records survived database/application restart |
| Overwrite protection | Restore into existing volumes refused |

[Source report](fresh-source.json) · [Destination report](fresh-restore.json) · [Executed checks](fresh-restore.txt)

## Before source loss

The later post is deliberately outside the encrypted checkpoint.

[![Source WordPress posts before deleting the original volumes](source-wordpress.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/5e30fd7040f7bde86ce79f85cf57875776b8ee18/docs/evidence/fresh-machine/source-wordpress.png)

## Restored on another machine

The protected record remains, the excluded record is absent, and a new authenticated write succeeds.

[![Restored WordPress posts and authenticated administrator](restored-wordpress.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/5e30fd7040f7bde86ce79f85cf57875776b8ee18/docs/evidence/fresh-machine/restored-wordpress.png)

## Measured checks

[![Actual recovery terminal with timing and running services](fresh-restore.png)](https://raw.githubusercontent.com/AnouarMohamed/traefik-swarm-infra/5e30fd7040f7bde86ce79f85cf57875776b8ee18/docs/evidence/fresh-machine/fresh-restore.png)

## Verify

From the repository root, run `python3 scripts/check_evidence.py --signatures` with Cosign installed. The checker requires the exact `disaster-recovery.yml@refs/heads/verify/recovery/fresh-machine` workflow identity and validates every committed asset against its signed checksum.

This is a synthetic WordPress/MySQL drill on disposable hosted VMs using local TLS. The checkpoint window is not a continuous-backup RPO or production guarantee. Other applications still need equivalent startup and functional recovery tests. Production backup schedules, durable off-site retention, key escrow and public DNS/ACME remain operator work. No credentials, encryption key or encrypted application state are included in this gallery.
