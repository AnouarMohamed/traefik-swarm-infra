# Route Catalog

## Public Routes

Set `BASE_DOMAIN` to an owned domain and `TRAEFIK_HOST` to the dashboard hostname. The table shows variable expansion, not literal DNS names.

| Host | Stack file | Router | Backend port | Controls |
| --- | --- | --- | --- | --- |
| `${TRAEFIK_HOST}` | `traefik/traefik.stack.yml` | `traefik` | `api@internal` | `authinfra`, `infra-ratelimit`, `infra-compress` |
| `por.${BASE_DOMAIN}` | `portainer/portainer-agent-stack.yml` | `portainer` | `9000` | `portainer-admin`, `infra-ratelimit` |
| `pip.${BASE_DOMAIN}` | `jenkins/jenkins-stack.yml` | `jenkins` | `8080` | `infra-ratelimit`, `authinfra` |
| `glpi.${BASE_DOMAIN}` | `glpi/glpi.stack.yml` | `glpi` | `80` | `infra-ratelimit`, `infra-compress` |
| `passvault.${BASE_DOMAIN}` | `passbolt/passbolt.stack.yml` | `passbolt` | `8080` | `infra-ratelimit`, `infra-compress` |
| `bi.${BASE_DOMAIN}` | `superset/superset-stack.yml` | `superset` | `8088` | `infra-ratelimit`, `infra-compress` |
| `mongo-panel.${BASE_DOMAIN}` | `mongo/mongo.stack.yml` | `mongo-express` | `8081` | `mongo-admin`, `infra-ratelimit` |
| `admin.${BASE_DOMAIN}` | `mysql-stack/mysql-stack.yml` | `phpmyadmin` | `80` | `infra-ratelimit`, `authinfra` |
| `dev.${BASE_DOMAIN}` | `mysql-dev/mysql-dev-stack.yml` | `phpmyadmin-dev` | `80` | `infra-ratelimit`, `authinfra` |
| `school-plus.${BASE_DOMAIN}` | `wordpress-apps/school-plus/school-plus.stack.yml` | `school-plus-wp` | `8080` | `authinfra`, `infra-ratelimit` |
| `invoice-plus.${BASE_DOMAIN}` | `wordpress-apps/invoice-plus/invoice-plus.stack.yml` | `invoice-plus-wp` | `8080` | `authinfra`, `infra-ratelimit` |
| `elysium-empyrean.${BASE_DOMAIN}` | `wordpress-apps/elysium-empyrean/elysium-empyrean.stack.yml` | `elysium-empyrean-wp` | `8080` | `infra-compress`, `infra-ratelimit` |
| `rotaract-casa-culture.${BASE_DOMAIN}` | `wordpress-apps/rotaract-casa-culture/rotaract-casa-culture.stack.yml` | `rotaract-casa-culture-wp` | `8080` | `infra-ratelimit` |
| `online-resume.${BASE_DOMAIN}` | `wordpress-apps/online-resume/online-resume.stack.yml` | `online-resume-wp` | `8080` | `infra-ratelimit` |
| `awka-wp.${BASE_DOMAIN}` | `wordpress-apps/awka-wp/awka-wp.stack.yml` | `awka-wp` | `8080` | `infra-ratelimit` |

## Route Categories

Infrastructure/admin:

- Traefik dashboard.
- Portainer.
- Jenkins.
- phpMyAdmin.
- Mongo Express.

Business/internal apps:

- GLPI.
- Superset.
- Passbolt.

Public website apps:

- WordPress sites.

## Route Review Checklist

- Is the route still needed?
- Is the hostname correct?
- Is DNS pointed at the edge?
- Is TLS enabled?
- Is the correct middleware attached?
- Does the route expose an admin surface?
- Does the service use the correct internal port?
- Does the service share its designated `edge-*` overlay with Traefik, and does `traefik.swarm.network` select it?

