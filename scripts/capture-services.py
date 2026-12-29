"""Capture real catalog UIs on a guarded disposable runner, using synthetic accounts."""
import base64
import json
import os
import pwd
import secrets
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from playwright.sync_api import sync_playwright
from applications import check, secret
from lab import TEMP, HTTPS_PORT, docker, require_job_swarm, service_container, wait

PRIVATE = TEMP / "gallery-credentials.json"


def prepare():
    require_job_swarm()
    credentials = {name: secrets.token_hex(20) for name in ("jenkins", "portainer", "superset")}
    credentials["edge"] = (TEMP / "dashboard-pass").read_text().strip()
    for name, service, path in [
        ("mongo", "mongo_mongo-express", "/run/secrets/MONGO_EXPRESS_PASSWORD"),
        ("mysql", "mysql-stack_db", "/run/secrets/MYSQL_PRIME_ROOT_PASSWORD")]:
        credentials[name] = docker("exec", service_container(service), "cat", path)
    PRIVATE.write_text(json.dumps(credentials))
    PRIVATE.chmod(0o600)
    secret("gallery-portainer-password", credentials["portainer"])
    docker("service", "update", "--detach", "--secret-add", "source=gallery-portainer-password,target=gallery-portainer-password",
           "--args", "-H tcp://tasks.agent:9001 --tlsskipverify --admin-password-file /run/secrets/gallery-portainer-password",
           "portainer_portainer")
    jenkins = service_container("jenkins-stack_jenkins")
    groovy = r'''
import jenkins.model.Jenkins
import hudson.model.FreeStyleProject
import hudson.security.HudsonPrivateSecurityRealm
import hudson.security.FullControlOnceLoggedInAuthorizationStrategy
import hudson.tasks.Shell
import jenkins.install.InstallState
Jenkins j = Jenkins.get()
def realm = new HudsonPrivateSecurityRealm(false)
realm.createAccount("galleryadmin", "PASSWORD_PLACEHOLDER")
j.setSecurityRealm(realm)
def strategy = new FullControlOnceLoggedInAuthorizationStrategy()
strategy.setAllowAnonymousRead(false)
j.setAuthorizationStrategy(strategy)
j.setInstallState(InstallState.RUNNING)
def job = j.getItem("swarm-reference-check") ?: j.createProject(FreeStyleProject, "swarm-reference-check")
job.setDescription("Executed on the disposable catalog runner; this is a real Jenkins build.")
job.getBuildersList().clear()
job.getBuildersList().add(new Shell("echo Verified disposable Swarm application; uname -s; java -version; test -d /var/jenkins_home"))
job.save()
j.save()
job.scheduleBuild2(0)
'''.replace("PASSWORD_PLACEHOLDER", credentials["jenkins"])
    docker("exec", "-i", jenkins, "sh", "-ec",
           "mkdir -p /var/jenkins_home/init.groovy.d; cat > /var/jenkins_home/init.groovy.d/gallery.groovy",
           data=groovy.encode())
    docker("service", "update", "--detach", "--force", "jenkins-stack_jenkins")
    cid = service_container("superset-stack_superset")
    # Pass the private password through stdin, not process arguments or logs.
    setup = "import json,sys,subprocess; p=json.load(sys.stdin); subprocess.run(['superset','fab','create-admin','--username','galleryadmin','--firstname','Gallery','--lastname','Operator','--email','gallery@example.invalid','--password',p],check=True)"
    try:
        docker("exec", "-i", cid, "python", "-c", setup, data=json.dumps(credentials["superset"]).encode())
    except RuntimeError:
        raise RuntimeError("Synthetic Superset account setup failed; private output omitted") from None
    check("pip", "/login", b"jenkins", "probe:" + credentials["edge"], timeout=240)
    user = pwd.getpwuid(os.getuid()).pw_name
    browser_env = [f"{name}={os.environ[name]}" for name in
                   ("RUNNER_TEMP", "GITHUB_SHA", "GITHUB_RUN_ID", "LAB_HTTPS_PORT")]
    subprocess.run(["sudo", "ip", "netns", "exec", "proof-client", "runuser", "-u", user, "--",
                    "env", *browser_env, sys.executable, __file__, "browser"], check=True)
    PRIVATE.unlink()
    jenkins = service_container("jenkins-stack_jenkins")
    docker("exec", jenkins, "rm", "/var/jenkins_home/init.groovy.d/gallery.groovy")


def capture():
    credentials = json.loads(PRIVATE.read_text())
    report = {"commit": os.environ["GITHUB_SHA"], "run_id": os.environ["GITHUB_RUN_ID"],
              "utc": datetime.now(timezone.utc).isoformat(), "source_address": "198.18.0.2", "screenshots": {}}
    with sync_playwright() as tool:
        browser = tool.chromium.launch(channel="chrome", args=[
            "--ignore-certificate-errors-spki-list=" + (TEMP / "edge.spki").read_text().strip(),
            "--host-resolver-rules=MAP *.swarm.test 198.18.0.1"])

        def page_for(host, basic=None):
            origin = f"https://{host}.swarm.test:{HTTPS_PORT}"
            page = browser.new_page(viewport={"width": 1600, "height": 1000}, device_scale_factor=1)
            def route(request):
                if not request.request.url.startswith(origin + "/"):
                    request.abort()
                    return
                headers = dict(request.request.headers)
                if basic:
                    headers["Authorization"] = "Basic " + base64.b64encode(basic.encode()).decode()
                request.continue_(headers=headers)
            page.route("**/*", route)
            return page, origin

        def fail(page, name, error):
            diagnostic = str(error)
            for value in credentials.values():
                diagnostic = diagnostic.replace(value, "[REDACTED]")
            for field in page.locator("input[type=password]").all():
                field.fill("")
            page.screenshot(path=f"dist/debug-{name}.png", full_page=True)
            raise RuntimeError(name + " verification failed: " + diagnostic) from None

        def snap(page, name, claim):
            page.evaluate("document.fonts.ready")
            page.screenshot(path=f"dist/service-{name}.png", animations="disabled", full_page=True)
            report["screenshots"][name] = {"file": f"service-{name}.png", "url": page.url, "proves": claim}
            print("PASS actual service screenshot: " + name, flush=True)

        page, origin = page_for("pip", "probe:" + credentials["edge"])
        page.goto(origin + "/login")
        try:
            page.locator("input[name=j_username]").fill("galleryadmin")
            page.locator("input[name=j_password]").fill(credentials["jenkins"])
            page.get_by_role("button", name="Sign in", exact=True).click()
            page.wait_for_url(origin + "/**")
            page.goto(origin + "/job/swarm-reference-check/lastBuild/console")
            page.get_by_text("Finished: SUCCESS", exact=False).wait_for(timeout=120000)
        except Exception as error:
            fail(page, "jenkins", error)
        snap(page, "jenkins", "Authenticated Jenkins console of a real successful shell build")
        page.close()

        page, origin = page_for("por")
        page.goto(origin + "/#!/auth")
        try:
            page.locator("input#username").fill("admin")
            page.locator("input#password").fill(credentials["portainer"])
            page.get_by_role("button", name="Login", exact=False).click()
            page.get_by_text("Environments", exact=True).first.wait_for(timeout=60000)
        except Exception as error:
            fail(page, "portainer", error)
        page.wait_for_timeout(2000)
        snap(page, "portainer", "Authenticated Portainer environment view through the allowed client address")
        page.close()

        page, origin = page_for("admin", "probe:" + credentials["edge"])
        page.goto(origin + "/")
        try:
            page.locator("#input_username").fill("root")
            page.locator("#input_password").fill(credentials["mysql"])
            page.locator("#input_go").click()
            page.get_by_text("Database server", exact=False).first.wait_for()
        except Exception as error:
            fail(page, "phpmyadmin", error)
        snap(page, "phpmyadmin", "Authenticated MySQL server and schema navigation; synthetic lab root account")
        page.close()

        page, origin = page_for("mongo-panel", "admin:" + credentials["mongo"])
        page.goto(origin + "/")
        page.get_by_text("Mongo Express", exact=False).first.wait_for()
        snap(page, "mongo", "Authenticated Mongo Express database view through the allowed client address")
        page.close()

        page, origin = page_for("bi")
        page.goto(origin + "/login/")
        try:
            page.locator("#username").fill("galleryadmin")
            page.locator("#password").fill(credentials["superset"])
            page.locator("input[type=submit],button[type=submit]").click()
            page.wait_for_url("**/superset/**")
        except Exception as error:
            fail(page, "superset", error)
        snap(page, "superset", "Authenticated Superset workspace; no production data sources configured")
        page.close()

        page, origin = page_for("passvault")
        page.goto(origin + "/auth/login")
        page.get_by_text("Passbolt", exact=False).first.wait_for()
        snap(page, "passbolt", "Passbolt authentication entry point; no claim of vault login or secret decryption")
        page.close()
        browser.close()
    Path("dist/service-gallery.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    if sys.argv[1:] == ["browser"]:
        capture()
    else:
        prepare()
