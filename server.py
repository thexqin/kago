"""kago - tiny local bridge between a browser page and the KataGo analysis engine.

Standard library only. Everything is served on 127.0.0.1 - nothing leaves the machine.

The page speaks KataGo's own analysis-engine JSON (docs: KataGo docs/Analysis_Engine.md). This server only carries
it and does what a browser cannot: start KataGo, see when it is ready, write one line per request, and keep the replies.

  GET  /              -> index.html
  GET  /status        -> {"ready": bool, "error": str|null}
  POST /katago        -> body = one KataGo request, unchanged: a query ({"id", "moves", "rules", ...}) or an action
                         ("terminate", "terminate_all", "query_models", "query_version", "clear_cache").
                         Returns {"ok": true} or {"error": ...}.
  GET  /result?id=    -> KataGo's latest response(s) for that id: {turnNumber: response} for a query,
                         {"action": response} for an action, {"error": response} if KataGo rejected it.
                         Once every response is final and has been fetched, the id is forgotten.
"""
import json
import os
import subprocess
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

ROOT = os.path.dirname(os.path.abspath(__file__))
ENGINE_DIR = os.path.join(ROOT, "engine")  # katago/, models/, logs/ - copy this one folder along
KATAGO = os.path.join(ENGINE_DIR, "katago", "katago.exe" if os.name == "nt" else "katago")
MODEL_DIR = os.path.join(ENGINE_DIR, "models")
CONFIG = os.path.join(ROOT, "analysis.cfg")
PORT = int(os.environ.get("KAGO_PORT", "8765"))
ACTIONS = ("terminate", "terminate_all", "query_models", "query_version", "clear_cache")


def find_models():
    """Main net = the last normal net by name; human net = the last net with "human" in its name (optional)."""
    nets = sorted(f for f in os.listdir(MODEL_DIR) if f.endswith((".bin.gz", ".txt.gz")))
    main = [f for f in nets if "human" not in f]
    human = [f for f in nets if "human" in f]
    if not main:
        sys.exit("No network found in engine/models/. See README.md.")
    return os.path.join(MODEL_DIR, main[-1]), (os.path.join(MODEL_DIR, human[-1]) if human else None)


class Engine:
    def __init__(self):
        if not os.path.isfile(KATAGO):
            sys.exit("KataGo not found at %s. Copy the engine/ folder next to server.py." % KATAGO)
        os.makedirs(os.path.join(ENGINE_DIR, "logs", "katago"), exist_ok=True)
        os.makedirs(os.path.join(ENGINE_DIR, "katago", "data"), exist_ok=True)
        main, human = find_models()
        cmd = [KATAGO, "analysis", "-config", CONFIG, "-model", main]
        if human:
            cmd += ["-human-model", human]  # used only by queries that set overrideSettings.humanSLProfile
        print("Starting:", " ".join(cmd), flush=True)
        self.proc = subprocess.Popen(
            cmd, cwd=ENGINE_DIR, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True, encoding="utf-8", bufsize=1)
        self.lock = threading.Lock()
        self.results = {}   # id -> {turnNumber | "action" | "error": latest response}
        self.expected = {}  # id -> how many final responses that request will give
        self.ready = False
        self.error = None
        threading.Thread(target=self._read_stdout, daemon=True).start()
        threading.Thread(target=self._read_stderr, daemon=True).start()

    def _read_stderr(self):
        log = open(os.path.join(ENGINE_DIR, "logs", "katago_stderr.log"), "w", encoding="utf-8")
        for line in self.proc.stderr:
            log.write(line); log.flush()
            print("[katago]", line.rstrip(), flush=True)
            if "ready to begin handling requests" in line:
                self.ready = True
        self.error = self.error or "KataGo exited (see engine/logs/katago_stderr.log)"
        self.ready = False

    def _read_stdout(self):
        for line in self.proc.stdout:
            try:
                msg = json.loads(line)
            except ValueError:
                continue
            if "error" in msg or "warning" in msg:
                print("[katago]", line.rstrip(), flush=True)
            with self.lock:
                box = self.results.get(msg.get("id"))
                if box is None:
                    continue  # terminated, or never asked for (e.g. the reply to a terminate)
                key = "error" if "error" in msg else "action" if "action" in msg else msg.get("turnNumber", 0)
                if "warning" in msg and "error" not in msg:
                    continue  # warnings (e.g. an unused field) are only logged
                box[key] = msg

    def send(self, req):
        """Forward one KataGo request. Returns None if sent, else an error message."""
        if not isinstance(req, dict) or not isinstance(req.get("id"), str) or not req["id"]:
            return "a request must be one JSON object with a string id"
        if self.proc.poll() is not None:
            return self.error or "KataGo is not running (see engine/logs/katago_stderr.log)"
        action = req.get("action")
        with self.lock:
            if action is not None:
                if action not in ACTIONS:
                    return "unknown action: %s" % action
                if action == "terminate":
                    self._forget(req.get("terminateId"))
                elif action == "terminate_all":
                    for qid in list(self.results):
                        self._forget(qid)
                else:  # query_models, query_version, clear_cache: one reply, kept for /result
                    self.results[req["id"]], self.expected[req["id"]] = {}, 1
            else:
                if req["id"] in self.results:
                    return "id %s is already in use" % req["id"]
                turns = req.get("analyzeTurns")
                self.results[req["id"]] = {}
                self.expected[req["id"]] = len(turns) if isinstance(turns, list) and turns else 1
            # re-serialised, so the request is always exactly one line on KataGo's stdin
            self.proc.stdin.write(json.dumps(req, separators=(",", ":")) + "\n")
            self.proc.stdin.flush()
        return None

    def _forget(self, qid):
        self.results.pop(qid, None)
        self.expected.pop(qid, None)

    def result(self, qid):
        with self.lock:
            box = self.results.get(qid)
            if box is None:
                return {}
            out = dict(box)
            final = sum(1 for k, r in box.items() if k == "error" or not r.get("isDuringSearch", False))
            if "error" in box or final >= self.expected.get(qid, 1):
                self._forget(qid)  # everything final has now been handed over
            return out


ENGINE = None


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # keep the console quiet

    def _send_body(self, body, ctype, code=200):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code=200):
        self._send_body(json.dumps(obj).encode(), "application/json", code)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path in ("/", "/index.html"):
            with open(os.path.join(ROOT, "index.html"), "rb") as f:
                self._send_body(f.read(), "text/html; charset=utf-8")
        elif url.path == "/status":
            self._json({"ready": ENGINE.ready, "error": ENGINE.error})
        elif url.path == "/result":
            self._json(ENGINE.result(parse_qs(url.query).get("id", [""])[0]))
        else:
            self._json({"error": "not found"}, 404)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        if self.path != "/katago":
            return self._json({"error": "not found"}, 404)
        try:
            req = json.loads(self.rfile.read(length) or b"null")
        except ValueError:
            return self._json({"error": "body is not JSON"}, 400)
        err = ENGINE.send(req)
        self._json({"error": err} if err else {"ok": True})


class Server(ThreadingHTTPServer):
    # On Windows, address reuse lets a second copy bind the same port silently and the two split the requests.
    allow_reuse_address = os.name != "nt"


def main():
    global ENGINE
    url = "http://127.0.0.1:%d/" % PORT
    try:
        server = Server(("127.0.0.1", PORT), Handler)  # before KataGo starts, so a second copy exits at once
    except OSError:
        print("Port %d is in use: kago is probably already running at %s" % (PORT, url), flush=True)
        if "--no-browser" not in sys.argv:
            webbrowser.open(url)
        sys.exit(1)
    ENGINE = Engine()
    print("kago running at", url, "(Ctrl+C to quit)", flush=True)
    if "--no-browser" not in sys.argv:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        ENGINE.proc.kill()


if __name__ == "__main__":
    main()
