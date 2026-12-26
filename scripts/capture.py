"""Capture the real Traefik dashboard and HTTP router table on a disposable runner."""

import os
from base64 import b64encode
from pathlib import Path

from playwright.sync_api import sync_playwright
from lab import HTTPS_ORIGIN


def capture_edge(browser, catalog=False):
    prefix = "catalog-" if catalog else ""
    password = (Path(os.environ["RUNNER_TEMP"]) / "dashboard-pass").read_text().strip()
    token = b64encode(f"probe:{password}".encode()).decode()
    page = browser.new_page(viewport={"width": 1600, "height": 900},
                            device_scale_factor=1.5)

    def local_only(route):
        if route.request.url.startswith(HTTPS_ORIGIN + "/"):
            route.continue_(headers={**route.request.headers, "Authorization": f"Basic {token}"})
        else:
            route.abort()

    page.route("**/*", local_only)
    page.goto(HTTPS_ORIGIN + "/dashboard/", wait_until="domcontentloaded")
    page.get_by_text("websecure").first.wait_for()
    page.evaluate("document.fonts.ready")
    # Wait until the browser has finished drawing the animated Traefik charts.
    page.wait_for_timeout(1800)
    page.screenshot(path=f"dist/{prefix}dashboard.png", animations="disabled",
                    clip={"x": 0, "y": 0, "width": 1600, "height": 695})
    page.goto(HTTPS_ORIGIN + "/dashboard/#/http/routers")
    if catalog:
        page.get_by_text("awka-wp", exact=False).first.wait_for()
        page.wait_for_timeout(750)
        page.screenshot(path="dist/catalog-routers.png", animations="disabled", full_page=True)
    else:
        page.get_by_text("http-catchall").first.wait_for()
        page.get_by_text("api@internal").first.wait_for()
        page.screenshot(path="dist/routers.png", animations="disabled",
                        clip={"x": 0, "y": 0, "width": 1600, "height": 480})
    page.close()


def launch_chrome(tool):
    # Scope the browser exception to the exact public key issued by this run.
    pin = (Path(os.environ["RUNNER_TEMP"]) / "edge.spki").read_text().strip()
    return tool.chromium.launch(channel="chrome", args=["--ignore-certificate-errors-spki-list=" + pin])


if __name__ == "__main__":
    with sync_playwright() as tool:
        browser = launch_chrome(tool)
        capture_edge(browser)
        browser.close()
