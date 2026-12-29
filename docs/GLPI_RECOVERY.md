# GLPI recovery on a fresh machine

The [GLPI recovery workflow](../.github/workflows/glpi-recovery.yml) uses two independent GitHub-hosted VMs and the catalog's pinned GLPI and MySQL images. This extends the earlier byte-matching cold archive tests into application behavior. It does not change or deploy an operator's installation.

## Verified result

The [successful run](https://github.com/AnouarMohamed/traefik-swarm-infra/actions/runs/52550485952) recovered in **193.856 seconds**, with a **46.854-second checkpoint window** and exactly one expected lost ticket. [Original screenshots and signed reports](evidence/glpi-recovery/README.md) show the original ticket and attachment, a new authenticated ticket and persistence after restart.

## Recovery contract

The source installs GLPI through its [documented CLI](https://help.glpi-project.org/documentation/cli), rotates the default administrator password, disables the other default accounts and enables a synthetic authenticated API client. Using the [GLPI REST API](https://help.glpi-project.org/documentation/modules/configuration/general/api/api), it creates a ticket, uploads a text attachment and associates that document with the ticket. Original browser login, ticket reads and downloaded attachment bytes must work before backup.

The drill stops GLPI and MySQL together. It archives `glpi_glpi-vol` (`/var/glpi`: uploaded documents, configuration, GLPI key material, logs and marketplace data; application code comes from the pinned image) and `mysql-vol` (database state and grants). The checksummed bundle and synthetic credentials are encrypted with restic. The CI-only `CI_DR_RESTIC_PASSWORD` secret is never uploaded; the encrypted transfer artifact expires after one day.

The source resumes and creates one later ticket that is intentionally outside the checkpoint. It captures the real UI, stops services, deletes both original volumes and requires the source endpoint to become unavailable. No source data volume is available to the destination.

The destination must have a different VM UUID, boot identity and Swarm ID and no pre-existing target volumes. It verifies and restores the encrypted archives, recreates runtime secrets and starts the same pinned images without reinstalling GLPI. It must then:

1. Accept the original administrator credentials through the API and browser.
2. Read the original ticket and its document association.
3. Download the original attachment with the same SHA-256.
4. Return HTTP 404 for the deliberately excluded post-checkpoint ticket before making any new write.
5. Create a new ticket through authenticated HTTPS with HTTP 201.
6. Preserve the protected ticket, attachment and new ticket after restarting GLPI and MySQL.
7. Reject a second restore invocation against the existing volumes.

Screenshots show actual ticket lists and ticket details before source loss, after recovery and after restart. The workflow signs the untouched screenshots, reports and terminal transcripts together.

## Timing and scope

RTO starts immediately before simulated source loss and ends only after the restart checks and browser verification. It includes queueing, artifact transfer and destination provisioning. The checkpoint age at loss is reported separately; one intentionally lost ticket demonstrates the nonzero recovery point. Cross-machine UTC measurements assume synchronized clocks. The destination's monotonic script duration is also reported.

The lab enforces a 1,200-second RTO budget and a 600-second checkpoint-age budget. These are test limits, not production SLAs. This exercise uses synthetic records, local TLS, one manager per VM and a temporary encrypted artifact transfer. It does not validate production DNS, ACME, scheduled backups, durable off-site retention, key escrow, plugins, external identity providers or email delivery.

To reproduce, configure the dedicated CI secret and dispatch **Fresh-machine GLPI recovery** on reviewed code. The destructive script rejects non-hosted execution, existing Swarms and existing target volumes. The reusable volume restore helper never overwrites an existing volume.

## Existing deployment migration

The old template mounted `glpi-vol` at `/var/www/html/glpi`. The pinned image declares `/var/glpi` as its data volume and `/var/www/glpi` as its working directory. This change corrects the named volume mount to `/var/glpi` and disables automatic installation and upgrades so operators control schema changes.

Do not redeploy over an existing installation before locating its actual `/var/glpi` mount using container inspection. It may be an anonymous volume that was absent from the old named-volume archives. Preserve that volume, its matching database and keys; copy a quiesced backup into the replacement named volume and verify a private restore first. An old empty archive from the wrong mount cannot reconstruct missing GLPI data. Earlier gallery claims remain byte-matching archive tests, not application recovery proof.

The reports also record the OS machine ID, but do not use it as the unique runner identity: hosted OS images can clone `/etc/machine-id`. The drill requires distinct hashed DMI VM UUIDs and boot IDs, an inactive destination Swarm and absent destination volumes.
