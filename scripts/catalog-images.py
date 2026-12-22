"""List the pinned upstream images used by stacks and monitoring."""
import json
import re
from pathlib import Path

paths = sorted(set(Path(".").glob("*/*stack.yml")) | set(Path("wordpress-apps").glob("*/*stack.yml")) | {Path("monitoring/compose.yml")})
refs = {}
for path in paths:
    for image in re.findall(r"^\s+image: ([^\s]+)", path.read_text(), re.M):
        if image.startswith("$"):
            continue
        if not re.fullmatch(r"[^@]+@sha256:[0-9a-f]{64}", image):
            raise ValueError(f"Unpinned image in {path}")
        refs.setdefault(image, []).append(str(path))
print(json.dumps({"include": [{"image": image, "key": re.sub("[^a-zA-Z0-9-]", "-", image.split("@")[0]), "sources": sources} for image, sources in sorted(refs.items())]}))
