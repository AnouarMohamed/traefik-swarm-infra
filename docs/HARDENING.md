# Verified hardening changes

The verification branch changes the network and resource contracts. Existing v1.0.0 screenshots describe the immutable prior release.

## Deployment changes

Set BASE_DOMAIN explicitly for all application stacks. Set TRAEFIK_HOST separately. Edge ports use host publication. Traffic must reach a node running the edge task. Configure DNS or a health-checked load balancer accordingly. A task moving to another node requires routing and persistent volume planning.

All services have CPU and memory ceilings. The initial budgets are 1 CPU per task, 2 GiB for Jenkins and Superset, 1 GiB for database and PHP applications, and 512 MiB for other services. These are reference budgets requiring representative load tests before adoption. WordPress uploads and POST bodies are capped at 32 MiB.

Create an internal overlay for each of db-awka-wp, db-elysium-empyrean, db-invoice-plus, db-online-resume, db-rotaract-casa-culture, db-school-plus, db-glpi and db-superset. The MySQL service joins these networks. Its admin UI retains mysql-net. Remove previous client attachments during a maintenance window. Each routed application uses its own encrypted edge overlay. Traefik joins each overlay and selects it through traefik.swarm.network. Run scripts/provision-edge-networks.sh with an explicit manager context before deploying the edge. It validates existing overlays and creates the encrypted networks listed in scripts/edge-networks.txt. The application lab checks 30 direct cross-site TCP connections in addition to the database grants.

Mongo templates use MONGO_ROOT_PASSWORD internally. MONGO_ROOT_SECRET selects the external secret and defaults to the legacy MOONGO_ROOT_PASSWORD for existing deployments. Renaming a reference never rotates an existing database password.

## Verification scope

The policy rejects ingress edge publication, missing CPU or memory limits, missing HTTPS rate limiting and common plaintext credential names. Jenkins and phpMyAdmin authentication is checked against service images independently of router names. This rule set requires further controls for arbitrary private application images.

The catalog vulnerability workflow inventories every pinned upstream image, including the monitoring stack. Its artifacts retain every severity. Inventory completion does not imply the images passed the custom-image release gate. Findings require review before broadening the gate.

Production notification destinations, owned public certificate targets and off-site backup storage must be supplied by the operator. The CI test verifies actual delivery to a temporary HTTP webhook and matching recovery of 20 encrypted cold volume archives. Public certificate renewal, production paging, off-site recovery and application startup from those archives remain unverified. See the [original evidence](evidence/hardening/README.md).
