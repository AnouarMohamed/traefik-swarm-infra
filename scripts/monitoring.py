"""Assert real samples before capturing Grafana, Loki and Alertmanager."""

import json
import os
import ssl
import time
from base64 import b64encode
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from playwright.sync_api import sync_playwright
from lab import HTTPS_ORIGIN

GRAFANA = "http://127.0.0.1:3000"
PROM = "http://127.0.0.1:9090"
AM = "http://127.0.0.1:9093"
ADMIN = Path(os.environ["GRAFANA_PASSWORD_FILE"]).read_text().strip()
PROBE = (Path(os.environ["RUNNER_TEMP"]) / "dashboard-pass").read_text().strip()


def auth(user, password):
    return {"Authorization": "Basic " + b64encode(f"{user}:{password}".encode()).decode()}


def get(url, **params):
    req = Request(url + "?" + urlencode(params))
    if url.startswith(GRAFANA + "/"):
        req.headers.update(auth("admin", ADMIN))
    with urlopen(req, timeout=5) as response:
        return json.load(response)


def wait_for(label, predicate, seconds=90):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        try:
            value = predicate()
            if value:
                print(f"PASS  {label}", flush=True)
                return value
        except (URLError, TimeoutError, ConnectionError) as error:
            print(label, error, flush=True)
        time.sleep(2)
    for path in ("alertmanagers", "alerts", "targets", "rules"):
        print(path, json.dumps(get(PROM + "/api/v1/" + path)["data"])[:2400])
    print("Received by Alertmanager", get(AM + "/api/v2/alerts"))
    print("Entry point counters", get(PROM + "/api/v1/query", query="traefik_entrypoint_requests_total")["data"])
    raise TimeoutError(label)


def query(expr):
    results = get(PROM + "/api/v1/query", query=expr)["data"]["result"]
    return float(results[0]["value"][1]) if results else None


def targets():
    active = get(PROM + "/api/v1/targets")["data"]["activeTargets"]
    status = {t["labels"]["job"]: t["health"] for t in active}
    return status if all(status.get(job) == "up" for job in ("traefik", "blackbox", "node", "cadvisor")) else None


def challenges():
    data = get(GRAFANA + "/api/datasources/proxy/uid/loki/loki/api/v1/query_range",
               query='{job="traefik"} | json | DownstreamStatus = 401', limit=50)
    return sum(len(stream["values"]) for stream in data["data"]["result"])


def alert():
    for item in get(AM + "/api/v2/alerts"):
        if item["labels"]["alertname"] == "TraefikAuthFailures" and item["status"]["state"] == "active":
            return {"labels": item["labels"], "startsAt": item["startsAt"], "state": item["status"]["state"]}


def exercise():
    # Requests stay on the loopback interface of this fresh runner.
    ctx = ssl.create_default_context(cafile=str(Path(os.environ["RUNNER_TEMP"]) / "lab-ca.crt"))
    generated = 0
    # Establish normal activity, exercise the alert, then restore normal traffic.
    for count, pause, challenge_every in [(16, 1.0, 0), (52, 0.5, 2), (16, 1.0, 0)]:
        for i in range(count):
            anonymous = challenge_every and i % challenge_every == 0
            request = Request(HTTPS_ORIGIN + "/dashboard/",
                              headers={} if anonymous else auth("probe", PROBE))
            try:
                with urlopen(request, context=ctx, timeout=5) as response:
                    status = response.status
            except HTTPError as error:
                status = error.code
            if status != (401 if anonymous else 200):
                raise RuntimeError(f"unexpected dashboard response {status}")
            generated += int(status == 401)
            time.sleep(pause)
    return generated


def screenshots():
    with sync_playwright() as tool:
        browser = tool.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": 1200, "height": 850}, device_scale_factor=1.5)
        login = page.request.post(GRAFANA + "/login", data={"user": "admin", "password": ADMIN})
        if not login.ok:
            raise RuntimeError(f"Grafana login returned {login.status}")
        for uid, label, name in [("swarm-edge", "HTTPS throughput", "grafana"),
                                  ("swarm-access", "HTTP 401", "loki")]:
            page.goto(f"{GRAFANA}/d/{uid}/swarm?from=now-1m&to=now&kiosk&theme=dark",
                      wait_until="domcontentloaded")
            page.get_by_text(label, exact=False).first.wait_for()
            page.wait_for_timeout(3000)
            body = page.locator("body").inner_text()
            if any(text in body for text in ("No data", "Panel plugin not found", "Query error")):
                raise RuntimeError(f"Missing data on {uid}: {body[:500]}")
            page.screenshot(path=f"dist/{name}.png", animations="disabled", full_page=True)
        page.goto(AM + "/#/alerts", wait_until="domcontentloaded")
        page.get_by_text("TraefikAuthFailures", exact=False).first.wait_for()
        page.get_by_text("Info", exact=True).first.click()
        page.get_by_text("More than 15 HTTPS", exact=False).first.wait_for()
        page.screenshot(path="dist/alertmanager.png", animations="disabled",
                        clip={"x": 0, "y": 0, "width": 1200, "height": 700})
        browser.close()


def main():
    evidence = {"targets": wait_for("all four scrape targets are up", targets)}
    wait_for("Grafana provisioned the edge dashboard", lambda: get(GRAFANA + "/api/dashboards/uid/swarm-edge"))
    wait_for("redirect probe matches HTTPS", lambda: query('probe_success{job="blackbox"}') == 1)
    wait_for("Prometheus discovered Alertmanager", lambda: get(PROM + "/api/v1/alertmanagers")["data"]["activeAlertmanagers"])
    # A counter needs a pre-traffic sample for increase() to measure the entire burst.
    failures = 'traefik_entrypoint_requests_total{entrypoint="websecure",code="401"}'
    baseline = wait_for("baseline 401 series", lambda: query("sum(" + failures + ")"))
    generated = exercise()
    evidence["generated_challenges"] = generated
    wait_for("Prometheus scraped every generated 401",
             lambda: (query("sum(" + failures + ")") or 0) >= baseline + generated, seconds=30)
    print("401 counter after traffic", query("sum(" + failures + ")"), flush=True)
    print("401 increase over one minute", query("sum(increase(" + failures + "[1m]))"), flush=True)
    wait_for("Prometheus is firing the auth alert", lambda: query('ALERTS{alertname="TraefikAuthFailures",alertstate="firing"}'))
    evidence["alert"] = wait_for("Alertmanager received the authentication alert", alert)
    receipt = Path(os.environ["ALERT_PROOF_RECEIPT"])
    def delivered():
        if not receipt.exists():
            return False
        return any(a["name"] == "TraefikAuthFailures" and a["status"] == "firing" for a in json.loads(receipt.read_text()))
    evidence["webhook_delivered"] = wait_for("Alertmanager delivered the firing webhook", delivered)
    evidence["loki_401_records"] = wait_for("Loki contains the generated challenges", lambda: n if (n := challenges()) >= generated else None)
    expressions = {
        "requests": 'sum(traefik_entrypoint_requests_total{entrypoint="websecure"})',
        "challenges": 'sum(traefik_entrypoint_requests_total{entrypoint="websecure",code="401"})',
        "p95_seconds": 'histogram_quantile(0.95, sum by (le) (rate(traefik_entrypoint_request_duration_seconds_bucket{entrypoint="websecure"}[1m])))',
        "probe_success": 'probe_success{job="blackbox"}',
        "cpu_series": "count(node_cpu_seconds_total)",
        "container_cgroups": 'count(container_memory_working_set_bytes{id=~".*docker.*"})',
    }
    samples = {key: query(expr) for key, expr in expressions.items()}
    evidence["samples"] = samples
    evidence["utc"] = datetime.now(timezone.utc).isoformat()
    evidence["commit"] = os.environ["GITHUB_SHA"]
    print(json.dumps(evidence, indent=2))
    if not all(v is not None and v > 0 for v in samples.values()) or samples["challenges"] < baseline + generated:
        raise RuntimeError("Missing samples or fewer challenges than generated")
    Path("dist/monitoring.json").write_text(json.dumps(evidence, indent=2, allow_nan=False) + "\n")
    screenshots()


if __name__ == "__main__":
    main()
