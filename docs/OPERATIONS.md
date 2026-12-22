# Operating the stacks

Use a Linux Swarm manager and an explicit Docker context. The scripts run Docker's stack renderer and [Conftest](https://www.conftest.dev/) with the [repository policy](../policy/swarm.rego) before deployment. The scripts pass the context to Docker on each call. They do not change the global context or source a shell script from an environment file.

## Edge bootstrap

Choose the context, replace the hostnames and provide an ACME contact. Application labels require `BASE_DOMAIN`; use a domain you control. Point DNS at your edge before enabling ACME.

```bash
export CTX=my-manager
export TRAEFIK_IMAGE=registry.example.com/ito/edge@sha256:REPLACE_WITH_VERIFIED_DIGEST
export LETSENCRYPT_EMAIL=operator@example.com
export TRAEFIK_HOST=edge.example.com
export BASE_DOMAIN=example.com
docker --context "$CTX" node ls
docker --context "$CTX" network create --driver overlay traefik-net
scripts/provision-edge-networks.sh "$CTX"
docker --context "$CTX" volume create letsencrypt
docker --context "$CTX" volume create traefik-logs
htpasswd -nB admin | docker --context "$CTX" secret create traefik-users-v1 -
./traefik/deploy.sh "$CTX"
docker --context "$CTX" stack services traefik
curl -I "https://$TRAEFIK_HOST/dashboard/"
```

Build the edge with `docker build -t registry.example.com/ito/edge:reviewed traefik` and push it before selecting a digest. The runtime runs as UID 65532. Grant that UID write access to existing log and ACME volumes and preserve file mode 0600 on acme.json. New empty volumes inherit permissions from the image. Use a local htpasswd binary. It prompts for the password without placing it in a command line. The default secret name is `traefik-users-v1`. Set `TRAEFIK_USERS_SECRET` to select another version. Keep one edge replica and ensure persistent volumes follow the task. With local storage on multiple managers, constrain placement to the node holding the data or provision shared storage. Changing the HAProxy config on an existing Swarm requires a new versioned Docker config name.

## Application bootstrap

Provision [volumes, networks and secrets](SECRETS_AND_VOLUMES.md) before deploying a stack. Docker's stack command does not build or distribute your custom image. Build from the narrow contexts below or select a verified published image. The deployment policy requires an immutable digest for each image.

```bash
docker build -f superset/Dockerfile -t registry.example.com/ito/superset:reviewed superset
docker build -f wordpress-apps/Dockerfile -t registry.example.com/ito/wordpress:reviewed wordpress-apps
```

After pushing to a registry reachable by each node, set `SUPERSET_IMAGE` and `WORDPRESS_IMAGE` to full references ending in `@sha256:…`. Keep registry credentials scoped to read access on worker nodes. For WordPress, copy each site's `sample.env` to its own `.env`. The examples use the Swarm DNS name `mysql-stack_db` and a unique account and database for each site. Provision each principal with privileges on only its own schema. Adapt the host, user and database if your naming differs. Use the site's Docker secret for the password. An existing volume may already contain a wp-config.php with a legacy plaintext password. Review it before switching.

Deploy data stacks before their consumers. Use the same context argument with every service script, for example `./mysql-stack/deploy.sh "$CTX"`. For Superset, use one replica for SQLite and the startup migration, then run `docker --context "$CTX" exec -it CONTAINER superset fab create-admin` on the node running the task. The command prompts for account details. Use a separately managed metadata database and migration job for production scaling.

## Restricted management

Mongo Express and Portainer require `MONGO_ADMIN_CIDRS` and `PORTAINER_ADMIN_CIDRS` respectively. Set each to trusted addresses. The edge uses host publication to preserve the source address. Verify permitted and denied clients through the actual external load balancer before enabling these routes. Never trust the entire ingress subnet. Prefer a private admin network. Portainer agents run only on Linux nodes explicitly labelled `portainer_agent=true`. The agent has administrative Docker access. Its internal overlay is encrypted and only the server joins the edge. The server uses the agent's self-signed transport with verification skipped, so keep the overlay private.

## Maintenance

`./cleanup/deploy.sh "$CTX"` previews dangling images labelled `io.itorchestra.disposable=true`. The optional `--apply` argument keeps Docker's confirmation prompt and prunes only labelled dangling images older than 72 hours. Retire any previously deployed cron container separately. Removing a file here will not stop a running job.

Before updating stateful images, back up data and rehearse vendor migration steps on copies. Moving from the baseline changes major versions of Traefik, Superset and Passbolt. Validate plugin, database, authentication and storage compatibility before moving any existing volume. See [change management](CHANGE_MANAGEMENT.md).

See [hardening migration details](HARDENING.md) for required domains, host publication, resource budgets and database overlays.
