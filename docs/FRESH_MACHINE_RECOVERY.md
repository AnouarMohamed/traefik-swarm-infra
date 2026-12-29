# Fresh-machine application recovery

The [recovery workflow](../.github/workflows/disaster-recovery.yml) uses two separate GitHub-hosted Linux machines. It exercises WordPress and MySQL using the repository's application templates and the pinned v1.1.0 edge and WordPress images. Other applications retain the earlier cold-archive coverage; this drill does not claim to restore Jenkins, MongoDB, GLPI or Passbolt.

## Verified result

The [December 28 run](https://github.com/AnouarMohamed/traefik-swarm-infra/actions/runs/52309251097) passed with **162.496 seconds RTO**, **52.347 seconds checkpoint age**, and exactly **one expected lost post-backup record**. [Original signed screenshots and reports](evidence/fresh-machine/README.md) are committed in the repository. Both original volumes were deleted before recovery on the independent destination.

## What the drill requires

The source installs a real WordPress site with a synthetic administrator, published post and uploaded file. It stops writers, archives the two persistent volumes and backs up the archives and application credentials into an encrypted restic repository. The encryption password is the dedicated repository Actions secret `CI_DR_RESTIC_PASSWORD`, a randomly generated value of at least 32 characters. It must not be a production backup key. The password is never included in artifacts; each job writes it into a private temporary file.

After the checkpoint, the source resumes, writes one additional record and verifies it over HTTPS. It then simulates source loss by stopping the services and deleting both original application volumes. The source endpoint must become unavailable before the encrypted state is uploaded. The encrypted transfer artifact expires after one day. It is temporary CI transport, not an off-site retention service.

The destination must have an inactive Docker Swarm, no target application volumes, a different machine identity and a different Swarm ID. It checks the encrypted repository, restores to a fresh directory, verifies archive checksums and extracts into newly created Docker volumes. [The restore helper](../scripts/volume-restore.sh) refuses existing destination volumes; the drill tests that refusal.

WordPress must then:

1. Serve the protected post and byte-identical uploaded file over verified TLS.
2. Accept the original administrator login using a real browser.
3. Reject the presence of the deliberately excluded post-backup record.
4. Accept a new authenticated REST API write with HTTP 201.
5. Retain both the old and new records after restarting MySQL and WordPress.

The browser uses WordPress's [cookie and nonce authentication](https://developer.wordpress.org/rest-api/using-the-rest-api/authentication/). Screenshots show the actual posts screen; terminal captures show the executed checks. The final job signs the original screenshots, transcripts and JSON reports with its GitHub workflow identity.

## Timing definitions

**RTO** runs from simulated source loss until the destination passes application checks, including the restart. It includes artifact upload/download, job queueing, destination provisioning and image pulls. It uses UTC clocks on the two hosted runners, so it assumes their clocks are synchronized. `destination_execution_seconds` separately measures the destination script with a monotonic clock and excludes prior runner setup and artifact download.

**Observed recovery-point window** is source-loss time minus the quiesced checkpoint time. Exactly one deliberately added post-backup record must be missing. This demonstrates a nonzero recovery-point window; it is not a claim of zero data loss or a measured continuous-backup RPO. The example lab budgets are 900 seconds RTO and 300 seconds checkpoint age, enforced by CI. They are not production SLAs.

## Reproduce

Configure the CI-only secret with `gh secret set CI_DR_RESTIC_PASSWORD` using a private random value, then dispatch **Fresh-machine application recovery** on the reviewed branch. Never run the destructive source drill on a real deployment; the script rejects non-hosted execution and existing Swarms.

Download `fresh-restore-evidence` after a successful run. Verify the checksum signature against this repository's exact workflow ref, then run `sha256sum --check --strict FRESH_RESTORE_SHA256SUMS` in the artifact directory. The JSON reports identify the commit, run, both machine/Swarm identities, recovery timings and scope. Keep the separate encrypted state and its password out of the public gallery.

Production still needs its own backup schedule, off-site storage and retention, protected key escrow, real DNS/ACME tests, and equivalent recovery drills for the remaining stateful applications.
