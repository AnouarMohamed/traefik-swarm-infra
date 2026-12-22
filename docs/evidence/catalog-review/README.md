# Upstream image review

[Inventory run](https://github.com/AnouarMohamed/traefik-swarm-infra/actions/runs/50530580377) scanned all 19 upstream application and monitoring images. The custom edge, WordPress and Superset images have separate build scans.

[Findings](findings.json) retain high and critical records, exact image digests and hashes of the complete original Trivy JSON artifacts. Download the original artifacts from the run to inspect lower severities and scanner metadata. The summaries are not signed release evidence.

The inventory found 16 critical records with listed fixes across MariaDB, MongoDB, MySQL, Mongo Express and phpMyAdmin. Counts can include several advisories for the same package. Review compatible upstream images and rerun application checks before changing digests. Never interpret a green inventory workflow as approval to deploy.
