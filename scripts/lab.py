"""Shared guard and Docker client for disposable GitHub-hosted Swarm tests."""

import os
import subprocess
import time
from pathlib import Path

TEMP = Path(os.environ["RUNNER_TEMP"])
HTTPS_PORT = int(os.environ.get("LAB_HTTPS_PORT", "18443"))
HTTPS_ORIGIN = f"https://127.0.0.1:{HTTPS_PORT}"


def require_job_swarm():
    if os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted" or os.environ.get("GITHUB_ACTIONS") != "true":
        raise RuntimeError("hosted runner required")
    expected = (TEMP / "proof-swarm-id").read_text().strip()
    if not expected or docker("info", "--format", "{{.Swarm.Cluster.ID}}") != expected:
        raise RuntimeError("refusing to operate outside this job's disposable Swarm")


def docker(*args, data=None, timeout=90):
    result = subprocess.run(["docker", *args], input=data, capture_output=True, timeout=timeout)
    if result.returncode:
        # Never log stdin or credentials.
        raise RuntimeError(f"docker {args[0]} failed: {result.stderr.decode()[:350]}")
    return result.stdout.decode().strip()


def wait(label, probe, timeout=100):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = probe()
        if value:
            return value
        time.sleep(0.5)
    raise TimeoutError(f"{label} did not converge within {timeout} seconds")


def service_container(service):
    ids = docker("ps", "-q", "--filter", f"label=com.docker.swarm.service.name={service}")
    return ids if len(ids) == 12 else None
