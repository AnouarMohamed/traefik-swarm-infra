# Route Catalog

## Public Routes

| Host | Stack file | Router | Backend port | Controls |
| --- | --- | --- | --- | --- |
| `traefik.itorchestra.com` | `traefik/traefik.stack.yml` | `traefik` | `api@internal` | `authinfra`, `infra-ratelimit`, `infra-compress` |
| `por.itorchestra.com` | `portainer/portainer-agent-stack.yml` | `portainer` | `9000` | `portainer-admin`, `infra-ratelimit` |
| `pip.itorchestra.com` | `jenkins/jenkins-stack.yml` | `jenkins` | `8080` | `infra-ratelimit`, `authinfra` |
| `glpi.itorchestra.com` | `glpi/glpi.stack.yml` | `glpi` | `80` | `infra-ratelimit`, `infra-compress` |
| `passvault.itorchestra.com` | `passbolt/passbolt.stack.yml` | `passbolt` | `8080` | `infra-ratelimit`, `infra-compress` |
| `bi.itorchestra.com` | `superset/superset-stack.yml` | `superset` | `8088` | `infra-ratelimit`, `infra-compress` |
| `mongo-panel.itorchestra.com` | `mongo/mongo.stack.yml` | `mongo-express` | `8081` | `mongo-admin`, `infra-ratelimit` |
| `admin.itorchestra.com` | `mysql-stack/mysql-stack.yml` | `phpmyadmin` | `80` | `infra-ratelimit`, `authinfra` |
| `dev.itorchestra.com` | `mysql-dev/mysql-dev-stack.yml` | `phpmyadmin-dev` | `80` | `infra-ratelimit`, `authinfra` |
| `school-plus.itorchestra.com` | `wordpress-apps/school-plus/school-plus.stack.yml` | `school-plus-wp` | `8080` | `authinfra` |
| `invoice-plus.itorchestra.com` | `wordpress-apps/invoice-plus/invoice-plus.stack.yml` | `invoice-plus-wp` | `8080` | `authinfra` |
| `elysium-empyrean.itorchestra.com` | `wordpress-apps/elysium-empyrean/elysium-empyrean.stack.yml` | `elysium-empyrean-wp` | `8080` | `infra-compress` |
| `rotaract-casa-culture.itorchestra.com` | `wordpress-apps/rotaract-casa-culture/rotaract-casa-culture.stack.yml` | `rotaract-casa-culture-wp` | `8080` | default TLS route |
| `online-resume.itorchestra.com` | `wordpress-apps/online-resume/online-resume.stack.yml` | `online-resume-wp` | `8080` | default TLS route |
| `awka-wp.itorchestra.com` | `wordpress-apps/awka-wp/awka-wp.stack.yml` | `awka-wp` | `8080` | default TLS route |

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
- Is the service attached to `traefik-net`?

