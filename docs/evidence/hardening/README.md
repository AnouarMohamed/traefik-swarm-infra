# Verified hardening results

[Successful CI run](https://github.com/AnouarMohamed/traefik-swarm-infra/actions/runs/50530580384) tested PR merge commit `9a594682a4c1825f173c1d8ae1b07f27b699cc67`, incorporating branch commit `0e58663c0065c034c760be785d580620d36e065e`. These are unchanged CI captures and reports with local [checksums](SHA256SUMS). They are not signed release assets. Click each image for full resolution.

## Access and isolation

Independent clients 198.18.0.2 and 198.18.0.3 test the same host-published allowlist. Portainer's public status response does not establish administrative access. All 30 direct cross-site backend connections fail, as do all 30 cross-site database selections. All 21 running services have CPU and memory ceilings.

[![Application checks and negative access tests](applications.png)](applications.png)

[Raw output](applications.txt) · [Routes, networks and resource limits](applications.json)

[![Running Swarm services](services.png)](services.png)

## Monitoring and recovery

A firing alert reached the test HTTP webhook. [The report](monitoring.json) records delivery and Prometheus/Loki results. This does not verify an operator's paging destination.

[![Live Grafana metrics](grafana.png)](grafana.png)

[![Firing alert in Alertmanager](alertmanager.png)](alertmanager.png)

The cold backup test stopped replicated services, captured 20 volume archives, encrypted them with restic and restored matching bytes to a fresh directory in 97.136 seconds. Coverage includes MongoDB, Jenkins, GLPI, Passbolt database/GPG/JWT volumes and the six WordPress sites. [Recovery output](volume-recovery.txt) · [Machine-readable scope](volume-recovery.json). This is archive integrity proof on the same runner; application startup after restoring those archives, off-site storage and recovery of externally stored secrets remain unverified.

[![Edge replacement, rollback and logical MySQL restore](recovery.png)](recovery.png)

[Drill timings and row hashes](recovery.json). All measurements describe disposable single-manager CI environments, not production availability.
