# Upstream image review

[Inventory run](https://github.com/AnouarMohamed/traefik-swarm-infra/actions/runs/51076237373) scanned all 19 upstream application and monitoring images. The custom edge, WordPress and Superset images have separate build scans.

[Findings](findings.json) retain high and critical records, exact image digests and hashes of the complete original Trivy JSON artifacts. The complete original reports are in [catalog-scans.tar.gz](https://github.com/AnouarMohamed/traefik-swarm-infra/releases/download/v1.1.0/catalog-scans.tar.gz), covered by the v1.1.0 signed checksums. The summary here is derived from those reports; verify its recorded report hashes against the signed archive.

The inventory found 16 critical records with listed fixes across MariaDB, MongoDB, MySQL, Mongo Express and phpMyAdmin. Counts can include several advisories for the same package. Review compatible upstream images and rerun application checks before changing digests. Never interpret a green inventory workflow as approval to deploy.
