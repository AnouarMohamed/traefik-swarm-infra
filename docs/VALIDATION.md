# Validation guide

## Check a checkout

Use Docker CLI, Bash, Python 3, ShellCheck and Conftest. The policy check can use the pinned Conftest image when the CLI is absent. Rendering uses temporary files with sample values and never deploys a service.

```bash
git ls-files -z '*.sh' | xargs -0 -r -n1 bash -n
git ls-files -z '*.sh' | xargs -0 -r shellcheck -S warning
scripts/validate.sh
python3 scripts/check_evidence.py --signatures
scripts/test-integrity.sh
```

The last two commands use Cosign 3. For a checksum-only check, run `python3 scripts/check_evidence.py`. The integrity test changes one byte of a temporary screenshot, checks that its digest fails, then recalculates the hash and checks that the signed manifest fails verification. The [Rego unit tests](../policy/swarm_test.rego) exercise positive and negative cases independently of the rendered templates. A line marked `FAIL` in the negative policy test is expected. The script verifies the specific message about the published database port and fails if the rejection is missing. Run `scripts/security.sh` from a clean checkout with a full Git history and a local Docker engine for Gitleaks, Checkov and Trivy.

## Reproduce the disposable tests

The [workflow](../.github/workflows/release.yml) runs on pull requests, pushes to `main` or `verify/**`, and release tags. A branch run does not publish packages. Open a job's artifacts to inspect all the results, including the raw JSON reports.

| Job | What it checks | Evidence |
| --- | --- | --- |
| Security | History, Dockerfiles, configuration, rendered stacks, negative policy control and evidence checksums | `policy.txt`, `policy.png`, `integrity.txt`, `security.txt` |
| Verify | Disposable Swarm, TLS, credentials, Docker API restrictions, metrics, logs, alerts and recovery | `smoke.log`, `monitoring.json`, `recovery.json` and browser and terminal captures |
| Images | Non-root runtime, health, software inventory and image vulnerability gate | Per-image build transcript, image ID, SPDX and Trivy reports |
| Applications | Second manager with temporary hostnames and test databases | `integration-smoke.log`, `applications.json`, `services.png`, catalog dashboard and routers |
| Publish and release | Tagged commit, tested Docker images, immutable digests, registry signatures and signed checksums | [Release assets and verification steps](RELEASE.md) |

Current CI publishes the edge on host ports **18080/18443**, configured by `LAB_HTTP_PORT` and `LAB_HTTPS_PORT`, to coexist with hosted-runner proxies on 443. Only the disposable edge copy and its HTTPS redirect port change. Host publication, TLS name validation and the independent source-address checks still run; the deployment templates remain on 80/443. The signed v1.1.0 evidence predates this CI port adjustment.

The lab [initializes a new Swarm](../scripts/smoke.sh) only on an inactive GitHub-hosted runner. Subsequent drills check the recorded cluster ID. Do not point this job at an existing manager. The [lab CA](../scripts/lab-tls.sh) lasts one day. Probes validate the certificate and reject an unrelated hostname. The browser trusts the ephemeral public key for dashboard capture.

The [catalog test](../scripts/applications.py) copies each application template to a temporary directory. It replaces the original domain with `*.swarm.test`, removes the ACME resolver, supplies generated credentials, and targets the loopback edge with TLS hostname verification. On a tag or the `verify/swarm` rehearsal branch it loads the tested image archives and compares Docker image IDs. On other development branches it builds locally. The two MySQL instances and MongoDB use separate internal overlays. Each WordPress instance uses the checked-in non-secret `sample.env` settings and its own database grant. A successful query on its own schema and error 1044 on every other site's schema are both required.

The [recovery drills](RECOVERY.md) intentionally break services. The [monitoring test](OBSERVABILITY.md) deliberately generates authentication challenges. These exercises run independently from the catalog so they cannot interrupt its probes.

## Verify a deployment you operate

Use a read-only check on the intended context first. Replace the examples with your chosen values.

```bash
docker --context "$CTX" node ls
docker --context "$CTX" network inspect traefik-net
docker --context "$CTX" stack ls
docker --context "$CTX" service ls
docker --context "$CTX" service ps traefik_RP
curl --head "http://$TRAEFIK_HOST/dashboard/"
curl --head "https://$TRAEFIK_HOST/dashboard/"
curl --user admin --head "https://$TRAEFIK_HOST/dashboard/"
```

Confirm the redirect, a trusted public certificate, an anonymous challenge and successful authenticated access. Test a permitted and a denied client for each restricted route. Verify a real application transaction, persistence and the selected alert delivery channel before relying on an installation. The lab does not contact your domains, issue public certificates, test multi-node failover or validate your backups.
