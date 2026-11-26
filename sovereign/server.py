import json, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from . import engine, audit, viz
ROOT = os.path.join(os.path.dirname(__file__), "..")
UI = open(os.path.join(os.path.dirname(__file__), "ui.html"), "rb").read()
SG = ["SCC", "BCR", "DPF", "IDTA", "UK_ADDENDUM", "NDPC_MECHANISM", "CAC_ASSESSMENT", "CN_STANDARD_CONTRACT", "SCC_BR"]

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, code, obj, ct="application/json"):
        b = obj if isinstance(obj, bytes) else json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type", ct); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path == "/": return self._send(200, UI, "text/html")
        if self.path == "/api/meta": return self._send(200, {"regions": list(engine.REGIONS.values()), "data_classes": engine.DATA_CLASSES, "subjects": ["EU","UK","NG","US","IN","BR","SA","CN"], "safeguards": SG})
        self._send(404, {"error": "not found"})
    def do_POST(self):
        try:
            b = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
            if self.path == "/api/decide":
                d = engine.decide(b); d["suggestions"] = engine.suggest(b) if d["verdict"] != "ALLOW" else []; return self._send(200, d)
            if self.path == "/api/audit":
                est = b.get("estate")
                if not est:
                    with open(os.path.join(ROOT, "examples", "estate.json"), encoding="utf-8") as f: est = json.load(f)
                a = audit.run(est)
                return self._send(200, {"summary": a["summary"], "html": viz.render(a)})
            self._send(404, {"error": "not found"})
        except (KeyError, ValueError, TypeError) as e: self._send(400, {"error": f"invalid input: {e}"})

def serve(port=8082): return ThreadingHTTPServer(("0.0.0.0", port), H)
