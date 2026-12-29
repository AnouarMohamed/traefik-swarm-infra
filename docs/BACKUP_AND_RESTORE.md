# Backups and restore testing

The [recovery job](RECOVERY.md) exercises a MySQL logical restore into a second empty service with a different volume. It compares the ordered rows and records their SHA-256. It never publishes credentials or a dump. A lab restore on the same manager leaves separate failure scenarios to test, including loss of a disk, node or encryption key.

## Back up one MySQL database

Use a Docker context pointing to the node running the database task. The [backup script](../scripts/mysql-backup.sh) refuses zero or multiple matching tasks. It requires one additional secret containing a MySQL [client option file](https://dev.mysql.com/doc/refman/8.4/en/option-file-options.html) with a `[client]` group, user and password. The default database stacks do not mount this optional credential.

1. Provision a dedicated backup account. Review the [MySQL 8.4 dump privileges](https://dev.mysql.com/doc/refman/8.4/en/mysqldump.html) for your views, triggers, routines and events.
2. Store its option file outside the checkout. Create a versioned Swarm secret from that file using the manager context. In the database service's `secrets` list, mount it as `backup-client` with a restrictive mode and the UID used for the dump. Declare the external secret at the top level. Review and deploy the change during a maintenance window.
3. Choose an existing private, encrypted parent directory on the machine running the command. The final directory must be new. Quiesce schema migrations for the duration of the dump.

```bash
backup="$HOME/private-backups/site-$(date -u +%Y%m%dT%H%M%SZ)"
scripts/mysql-backup.sh "$DB_NODE_CONTEXT" mysql-stack_db site_db "$backup"
(cd "$backup" && sha256sum --check SHA256SUMS)
```

The script streams one InnoDB schema through gzip under a private umask. It includes triggers, events and routines. It does not archive MySQL account grants, binary logs, GTID state or filesystem uploads. Compression offers no confidentiality. Encrypt and transfer both files to access-controlled off-node storage. Keep a trusted copy of the digest separately.

## Restore to a separate empty instance

Provision a new service and volume isolated from the original. Use a separate restore account whose client option file is mounted at `/run/secrets/restore-client`. Confirm the target container and database are disposable before importing. A dump can overwrite existing tables and execute SQL, so use a trusted backup.

```bash
(
  set -euo pipefail
  cd "$backup"
  sha256sum --check SHA256SUMS
  gzip -t site_db.sql.gz
  gzip -dc site_db.sql.gz | docker --context "$RESTORE_CONTEXT" exec -i "$RESTORE_CONTAINER" \
    mysql --defaults-extra-file=/run/secrets/restore-client
)
```

Compare row counts and ordered content hashes against a snapshot taken at the same consistency point. Reconcile accounts and grants separately. Validate login, a representative write and application reads on a private clone. Record the restore time, data cutoff, tested schema and rollback decision before any cutover.

## State to protect together

| Workload | Required recovery material | Validation on the restored copy |
| --- | --- | --- |
| Traefik | ACME account, certificates, access policy and htpasswd material | UID 65532 can write the certificate file, mode 0600 is preserved and the protected route challenges clients. |
| WordPress | Each database, uploads, configuration and corresponding secret | Media renders and only the correct site account can select the schema. |
| MySQL and MongoDB | Consistent logical backups, account grants and point-in-time recovery logs if required | Collections or tables can be read with the intended account. |
| Passbolt | MariaDB, GPG and JWT volumes, server key material and configuration | Existing users can decrypt a test item. |
| Superset | Metadata database and matching encryption key | A saved dashboard can query its data source. |
| Jenkins and GLPI | Jenkins home, encryption material, GLPI database, configuration and attachments | A controlled test job works and an existing ticket attachment opens. |
| Monitoring | Grafana, Prometheus and Loki volumes, rules and access policy | Data sources work, queries return history and a test alert reaches its receiver. |

Follow vendor-specific consistency and encryption procedures for each workload. Preserve old volumes until restore validation and rollback review are complete. Never commit dumps, private keys, real access logs, cookies or ACME storage.

## Cold volume recovery bundles

The scripts/volume-backup.sh tool accepts an explicit Docker node context, a new private output directory and a list of existing local volumes. It refuses volumes mounted by running containers. Stop or scale down every writer first and keep them stopped until the complete bundle is captured. Also prevent another operator or scheduler from restarting writers during capture. Passbolt requires its database, GPG and JWT volumes from the same stopped interval. Include Jenkins home, GLPI attachments and database, Mongo database and configuration, WordPress uploads and databases, Superset metadata and the matching secrets from your private credential store.

Set BACKUP_HELPER_IMAGE to a verified digest with GNU tar. The capture preserves numeric ownership, permissions, ACLs and extended attributes. It checks that volumes exist before mounting, and never stops production workloads itself.

Initialize an operator-owned restic repository once, then set RESTIC_REPOSITORY and RESTIC_PASSWORD_FILE. Run scripts/backup-store.sh BUNDLE to verify the bundle checksums, encrypt and transfer it, and check repository structure. Keep the password recovery material independently. A repository on the source host is useful for tests but does not survive loss of that host.

Run scripts/backup-restore.sh FULL_SNAPSHOT_ID NEW_DIRECTORY to restore and verify into a fresh directory. Check SHA256SUMS inside the restored bundle. Import volume archives only into empty replacement volumes on a separate environment. Recreate the original volume mappings, accounts and private runtime secrets before starting the applications. Verify login, existing attachments and decryption of a test Passbolt item before cutover.

The CI volume drill restores every captured archive and compares its SHA-256. It does not yet prove that each restored application can start, nor does it cover a separate backup host. Existing MySQL logical restoration continues to verify all 500 rows independently.

## Verified fresh-machine application restore

The [two-machine drill](FRESH_MACHINE_RECOVERY.md) restores WordPress/MySQL from encrypted cold archives after deleting the source volumes. It verifies original login, uploaded-file bytes, a new authenticated write and persistence after restart. Recovery took 162.496 seconds with a 52.347-second checkpoint window and one expected lost post. [Signed screenshots and reports](evidence/fresh-machine/README.md) record the scope.

Use `scripts/volume-restore.sh CONTEXT BUNDLE VOLUME...` with the pinned GNU tar helper to restore into newly created volumes; it refuses existing volumes. The remaining applications still require their own functional recovery drills, and this temporary CI transfer does not provide production off-site retention.

## GLPI data mount correction

The current GLPI template mounts `/var/glpi`, the pinned image's persistent data directory. The previous `/var/www/html/glpi` mount did not protect the active GLPI data. Before updating an existing installation, identify and preserve its actual data volume and matching MySQL state; follow the [GLPI migration and recovery procedure](GLPI_RECOVERY.md#existing-deployment-migration). A byte-matching archive of the old wrong mount is not evidence of recoverable GLPI attachments or configuration.
