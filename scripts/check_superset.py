"""Exercise the installed application and constrain the one downstream override."""

import re
from importlib import metadata
from urllib.request import urlopen

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from PIL import features
from superset.utils import screenshot_utils

incompatible = set()
for package in metadata.distributions():
    for raw in package.requires or []:
        requirement = Requirement(raw)
        if requirement.marker and not requirement.marker.evaluate():
            continue
        version = metadata.version(requirement.name)
        if version not in requirement.specifier:
            incompatible.add((canonicalize_name(package.name), canonicalize_name(requirement.name), version))

if incompatible != {("apache-superset", "pillow", "13.0.0")}:
    raise RuntimeError(f"Re-evaluate the Pillow override and dependency lock: {incompatible}")

if not features.check("zlib") or not features.check("jpg") or screenshot_utils.Image.__version__ != "13.0.0":
    raise RuntimeError("Superset cannot load the expected Pillow codecs")
print("PASS  Pillow 13 security override is the only constraint exception. PNG and JPEG codecs loaded.")

origin = "http://127.0.0.1:8088"
with urlopen(origin + "/login/", timeout=10) as login:
    html = login.read().decode()
    if login.status != 200 or "superset" not in html.lower():
        raise RuntimeError("Missing Superset login page")
    asset = re.search(r'src="(/static/assets/[^"]+\.js)"', html)
    if not asset:
        raise RuntimeError("Missing frontend asset")
with urlopen(origin + asset.group(1), timeout=10) as response:
    if response.status != 200 or "javascript" not in response.headers["Content-Type"] or not response.read(32):
        raise RuntimeError("Broken Superset frontend")
print("PASS  Superset login and JavaScript returned 200")
