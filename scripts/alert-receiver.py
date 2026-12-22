"""Disposable authenticated notification receiver for the hosted CI lab."""
import hmac
import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted":
    raise SystemExit("Hosted CI only")

token = os.environ["ALERT_PROOF_TOKEN"]
receipt = Path(os.environ["ALERT_PROOF_RECEIPT"])

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def do_POST(self):
        if not hmac.compare_digest(self.path, "/" + token):
            self.send_error(403)
            return
        size = int(self.headers.get("Content-Length", "0"))
        if not 0 < size < 100000:
            self.send_error(413)
            return
        try:
            body = json.loads(self.rfile.read(size))
            alerts = [{"name":a.get("labels",{}).get("alertname"), "status":a.get("status")} for a in body["alerts"]]
            prior = json.loads(receipt.read_text()) if receipt.exists() else []
            temporary = receipt.with_suffix(".tmp")
            temporary.write_text(json.dumps(prior + alerts))
            temporary.replace(receipt)
        except (ValueError, KeyError):
            self.send_error(400)
            return
        self.send_response(200)
        self.end_headers()

HTTPServer(("0.0.0.0",18093),Handler).serve_forever()
