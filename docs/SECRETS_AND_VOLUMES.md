# Secret and state inventory

Supply external resources on the target Swarm. Use a password manager for the source material and preserve the recovery copies separately. File names here describe secret references only.

| Stack | External Swarm secrets | Persistent state and networks |
| --- | --- | --- |
| Traefik | `traefik-users-v1`, selected by `TRAEFIK_USERS_SECRET` | `letsencrypt`, `traefik-logs`, `traefik-net` |
| MySQL | `MYSQL_PRIME_ROOT_PASSWORD` | `mysql-vol`, `mysql-net` |
| MySQL development | `MYSQL_DEV_ROOT_PASSWORD` | `mysql-dev` volume and network |
| Mongo | `MOONGO_ROOT_PASSWORD` (original spelling), `MONGO_EXPRESS_PASSWORD`, `MONGO_EXPRESS_SESSION`, `MONGO_EXPRESS_COOKIE` | `mongo-db` and `mongo-config` volumes, `mongo-db` network |
| Passbolt | `PASSBOLT_DB_DATABASE`, `PASSBOLT_DB_USER`, `PASSBOLT_DB_PASSWORD`, `PASSBOLT_ROOT_PASSWORD` | Stack-managed database, GPG and JWT volumes on a separate database network |
| Superset | `superset-key-v1`, selected by `SUPERSET_KEY_SECRET` | `superset-vol`, `mysql-net` |
| WordPress | `<site>-db-password` per site | External site volume, `mysql-net` and non-secret site settings in `.env` |
| Jenkins / GLPI / Portainer | Provision application credentials through their setup flows | External `jenkins-home`, stack-managed GLPI and Portainer data |

All routed services also use `traefik-net`. Create external networks as overlays and ensure each volume exists on the intended node. An empty same-named volume on another node is a different dataset.

## Provisioning and rotation

Use `docker --context "$CTX" secret create NAME - < /secure/path` with a protected source. Generate the Superset key with a cryptographically random value, for example `openssl rand -base64 42`. Keep it alongside an encrypted metadata backup. Create the edge htpasswd secret with the [bootstrap command](OPERATIONS.md).

1. Identify every service consuming the secret and its stable mount path.
2. Create a new versioned name. Keep the previous version during rollout.
3. Update the selected secret and redeploy the service. Check task health, valid access and rejection of old credentials.
4. Roll back if any check fails. Retire the old secret only after the rollback window closes.

Database initialization passwords are special. Replacing a mounted file does not change an existing account. Rotate the database principal and its consumers together. Superset also requires re-encryption for a key change.
