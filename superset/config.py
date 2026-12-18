"""Local overrides loaded through SUPERSET_CONFIG_PATH at runtime."""

from pathlib import Path

SECRET_KEY = Path("/run/secrets/superset-key").read_text().strip()
if len(SECRET_KEY) < 32:
    raise RuntimeError("A strong Superset secret of at least 32 characters is required")

ENABLE_PROXY_FIX = True
SESSION_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
ENABLE_CORS = False
FEATURE_FLAGS = {"EMBEDDED_SUPERSET": False}
