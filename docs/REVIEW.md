# Review and portfolio value

The external review's 7/10 reference-design and 5.5/10 production-deployment split was reasonable for v1.0.0. The strongest findings concerned source addresses, shared networks, incomplete policy enforcement, recovery coverage and upstream scan coverage. Portainer's anonymous status endpoint is public by design; its HTTP 200 alone does not prove unauthenticated administrative access.

With the [verified hardening](evidence/hardening/README.md), my assessment is **8/10 as a DevSecOps reference project**, while **production readiness remains around 6/10** until target-specific access, vulnerability remediation, complete application recovery coverage and availability are established. These are qualitative review scores, not certifications.

| Review finding | Result and evidence |
| --- | --- |
| Swarm ingress obscures client IP | Host publication; two independent client addresses prove allow and deny decisions. External load balancers still require validation. |
| Missing rate and resource limits | Every HTTPS router has rate limiting; all 21 running catalog services have CPU and memory limits. Budgets need load tests. |
| Router-name and credential policy gaps | Image-based authentication checks for sensitive tools, expanded credential names, required rate/resource limits and negative policy tests. Arbitrary custom applications still need explicit review. |
| Flat database and edge networks | Separate database client overlays and encrypted per-backend edge overlays; 30 direct backend connection denials and 30 schema denials. The shared database server and edge remain trusted components. |
| Alerts never leave Alertmanager | Actual delivery to a temporary webhook is tested. An operator must configure and verify production paging. |
| Only MySQL backup proof | Encrypted cold archive capture and byte-matching restore cover 20 catalog volumes. A separate [fresh-machine WordPress/MySQL drill](evidence/fresh-machine/README.md) verifies login, uploads, writes and restart persistence with measured recovery time and expected data loss. Remaining application restores, scheduled off-site backups and external secret recovery remain open. |
| Only three images scanned | All 19 pinned upstream images are inventoried alongside the three custom builds. Unresolved critical findings remain; inventory is not a deployment approval. |
| Domains and historical documentation | Required BASE_DOMAIN, explicit host-publication migration guidance, and corrected Traefik architecture decisions. Legacy Mongo secret names retain a documented compatibility option. |

For a profile or interview, link directly to the original screenshots, JSON results, signed release and workflow. Describe the work as: “Built and verified a Docker Swarm reference platform with policy enforcement, isolated backend networks, signed OCI releases, SBOMs, alert-delivery checks and recovery drills.” Keep the disposable CI scope explicit.

The fresh-machine WordPress/MySQL restore now has signed proof: 162.496 seconds RTO, 52.347 seconds checkpoint age and one expected lost post. The next projects with the most value are equivalent restores for the other stateful applications, an SSO/MFA management boundary, vulnerability remediation with compatibility tests, and a multi-manager failure exercise with persistent data placement. These supply stronger evidence than adding more dashboards or application templates.

GLPI/MySQL now also has [signed fresh-VM recovery proof](evidence/glpi-recovery/README.md): 193.856 seconds recovery, a 46.854-second checkpoint window and one expected lost ticket. The drill exposed and corrected the GLPI persistent-data mount; earlier archive-only checks did not cover the application’s active data. Original login, ticket attachment bytes and new writes after restart are verified.
