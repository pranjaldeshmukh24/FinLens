"""Single-owner FinLens workstation. Run python3 server.py --open."""
import argparse
import contextlib
import hashlib
import importlib.util
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
import mimetypes
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import time
from urllib.parse import urlsplit
import uuid
import webbrowser
import models

ROOT = Path(__file__).resolve().parent
STATE = Path.home() / ".finlens" / "research-v2"
KEEP_SECONDS = 30 * 86400
MAX_BODY = 512 * 1024
ASSETS = {"benchmark/corpus-complete/regression/results.json", "benchmark/corpus-complete/fresh-replay.json", "benchmark/fresh-first-run.json", "benchmark/replay.json", "core.mjs", "numbers.mjs", "retrieval.mjs", "telemetry.mjs", "benchmark/results.json","experiments/retrieval.json"}
WEB_ASSET = re.compile(r"(?:[a-zA-Z0-9_-]+/)*[a-zA-Z0-9_.-]+\.(?:css|js|mjs|svg|ico|png|webp|woff2|html|woff2|txt)$")


class EventStore:
    def __init__(self, directory):
        directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        directory.chmod(0o700)
        self.path = directory / "events.sqlite3"
        with contextlib.closing(sqlite3.connect(self.path, timeout=10)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS events(id TEXT PRIMARY KEY, created INTEGER NOT NULL, payload TEXT NOT NULL)")
            self._expire(db)
        self.path.chmod(0o600)

    def _expire(self, db):
        db.execute("PRAGMA secure_delete=ON")
        db.execute("DELETE FROM events WHERE created < ?", (int(time.time()) - KEEP_SECONDS,))

    @contextlib.contextmanager
    def connection(self):
        with contextlib.closing(sqlite3.connect(self.path, timeout=10)) as db, db:
            self._expire(db)
            yield db

    @staticmethod
    def validate(event):
        if not isinstance(event, dict) or not isinstance(event.get("id"), str):
            raise ValueError("Invalid event.")
        uuid.UUID(event["id"])
        result = event.get("result")
        if (not isinstance(event.get("at"), str) or not isinstance(event.get("question"), str)
                or not isinstance(result, dict) or not isinstance(result.get("text"), str)
                or not isinstance(result.get("status"), str)
                or event.get("feedback") not in (None, "up", "down")
                or event.get("review") not in (None, "pass", "fail", "uncertain")):
            raise ValueError("Invalid event fields.")
        ms = event.get("latencyMs", 0)
        if type(ms) not in (int, float) or not math.isfinite(ms) or ms < 0:
            raise ValueError("Invalid latency.")

    def save(self, event):
        self.validate(event)
        payload = json.dumps(event, allow_nan=False, ensure_ascii=False)
        with self.connection() as db:
            db.execute("INSERT INTO events VALUES (?, ?, ?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload",
                       (event["id"], int(time.time()), payload))

    def update_judge(self, previous, judge):
        with self.connection() as db:
            row = db.execute("SELECT payload FROM events WHERE id=?", (previous["id"],)).fetchone()
            if not row:
                return False
            current = json.loads(row[0])
            if (current.get("judge") or current["result"] != previous["result"]
                    or current["question"] != previous["question"]):
                return False
            current["judge"] = judge
            db.execute("UPDATE events SET payload=? WHERE id=?", (json.dumps(current), previous["id"]))
            return True

    def events(self):
        with self.connection() as db:
            return [json.loads(row[0]) for row in db.execute(
                "SELECT payload FROM events ORDER BY created DESC, rowid DESC")]

    def clear(self):
        with self.connection() as db:
            db.execute("DELETE FROM events")


def asset(root, path):
    name = path[1:] or "index.html"
    if name in ASSETS or re.fullmatch(r"data/(?:catalog|coverage|financial|chunks|lsa)\.json(?:\.gz)?", name):
        target = root / name
    else:
        web_name = name.removeprefix("web/")
        if not WEB_ASSET.fullmatch(web_name) or any(p.startswith(".") for p in web_name.split("/")):
            return None
        target = root / "web" / web_name
    if target.resolve() != target or not target.is_file():
        return None
    return target


class Handler(BaseHTTPRequestHandler):
    server_version = "FinLens"
    sys_version = ""

    def setup(self):
        super().setup()
        self.connection.settimeout(12)

    def log_message(self, *_):
        pass  # Never print request text or query strings.

    def headers_for(self, status, mime, size):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(size))
        self.send_header("Cache-Control", "private, no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()

    def reply(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False, allow_nan=False).encode()
        self.headers_for(status, "application/json; charset=utf-8", len(body))
        if self.command != "HEAD":
            self.wfile.write(body)

    def read_json(self):
        if self.headers.get_content_type() != "application/json":
            raise ValueError("Requires JSON.")
        if self.headers.get("Transfer-Encoding"):
            raise ValueError("Chunked uploads are unsupported.")
        size = int(self.headers.get("Content-Length", "0"))
        if not 0 < size <= MAX_BODY:
            raise ValueError("Invalid request size.")
        body = json.loads(self.rfile.read(size))
        if not isinstance(body, dict):
            raise ValueError("Expected a JSON object.")
        return body

    def dispatch(self):
        try:
            host = self.headers.get("Host", "")
            port = self.server.server_port
            origin = self.headers.get("Origin")
            if (host not in (f"127.0.0.1:{port}", f"localhost:{port}")
                    or (origin and origin != "http://" + host)
                    or self.headers.get("Sec-Fetch-Site") not in (None, "same-origin", "none")):
                return self.reply({"error": "Local requests only."}, 403)
            path = urlsplit(self.path).path
            store = self.server.store
            if self.command in ("GET", "HEAD"):
                if path == "/api/events":
                    return self.reply({"events": store.events()})
                if path == "/api/model":
                    return self.reply(models.configuration())
                if path == "/api/calibration":
                    return self.reply(models.calibration(store.events()))
                file = asset(self.server.root, path)
                if file:
                    mime = {".mjs": "text/javascript", ".js": "text/javascript",
                            ".gz": "application/gzip"}.get(file.suffix) or mimetypes.guess_type(file.name)[0]
                    with file.open("rb") as src:
                        self.headers_for(200, mime or "application/octet-stream", os.fstat(src.fileno()).st_size)
                        if self.command != "HEAD":
                            shutil.copyfileobj(src, self.wfile)
                    return
            elif self.command == "POST" and path == "/api/events":
                store.save(self.read_json())
                return self.reply({"ok": True})
            elif self.command == "DELETE" and path == "/api/events":
                store.clear()
                return self.reply({"ok": True})
            elif self.command == "POST" and path == "/api/model":
                return self.reply(models.run_model(self.read_json()))
            return self.reply({"error": "Unknown resource."}, 404)
        except models.ModelError as exc:
            return self.reply({"error": str(exc)}, 503)
        except (ValueError, TypeError, OverflowError, RecursionError):
            return self.reply({"error": "Invalid request."}, 400)
        except sqlite3.Error:
            return self.reply({"error": "Local database not available."}, 503)
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            pass

    do_GET = do_HEAD = do_POST = do_DELETE = dispatch


def create_server(port, store, root=ROOT):
    httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    httpd.root = root.resolve()
    httpd.store = store
    return httpd


def import_once():
    source = Path.home() / "Projects" / "FinLens"
    raw = source / "data" / "raw"
    if not raw.is_dir() or not (ROOT / "ingest.py").is_file():
        return
    fingerprint = hashlib.sha256((ROOT / "ingest.py").read_bytes())
    for path in sorted(raw.rglob("*")):
        if path.is_file() and path.suffix.lower() in (".pdf", ".xlsx"):
            fingerprint.update(str((path.relative_to(raw), path.stat().st_size, path.stat().st_mtime_ns)).encode())
    marker = STATE / ("import-" + hashlib.sha256(str(ROOT).encode()).hexdigest()[:12])
    output = ROOT / "data" / "chunks.json.gz"
    if output.exists() and marker.exists() and marker.read_text() == fingerprint.hexdigest() + str(output.stat().st_mtime_ns):
        return
    if not importlib.util.find_spec('fitz'):
        print('PyMuPDF unavailable. The built-in index is active. To add PDFs, use Reports in your browser.')
        return
    old=output.stat().st_mtime_ns if output.exists() else None
    print("Indexing local FinLens reports. This can take a few minutes on first launch.", flush=True)
    process = subprocess.run([sys.executable, "ingest.py", "--from-root", str(source), "--merge"], cwd=ROOT)
    if process.returncode != 0 or not output.exists():
        print("Import did not complete. Check the source coverage in the app.")
        return
    if output.stat().st_mtime_ns != old and importlib.util.find_spec('sklearn'):
        print('Rebuilding the local vector index for the expanded reports.',flush=True)
        if subprocess.run([sys.executable, 'train.py'],cwd=ROOT).returncode:
            print('Vector rebuild failed. Using text retrieval for the new index.')
    marker.write_text(fingerprint.hexdigest() + str(output.stat().st_mtime_ns))


def judge_pending(store, limit):
    if not models.configuration()["judge"]:
        raise SystemExit("Set FINLENS_JUDGE to an installed local model first.")
    jobs = [event for event in store.events() if not event.get("judge")][:limit]
    updated = errors = 0
    for event in jobs:
        try:
            judgment = models.run_model({"action": "judge", "question": event["question"], "result": event["result"]})
            updated += int(store.update_judge(event, judgment))
        except (ValueError, models.ModelError):
            errors += 1
    return {"attempted": len(jobs), "saved": updated, "errors": errors,
            "skippedConcurrentChange": len(jobs) - updated - errors}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--open", action="store_true")
    parser.add_argument("--merge-local", action="store_true")
    parser.add_argument("--judge-pending", action="store_true")
    parser.add_argument("--limit", type=int, default=30)
    parser.add_argument("--calibrate", action="store_true")
    args = parser.parse_args()
    os.umask(0o077)
    store = EventStore(STATE)
    if args.judge_pending:
        if not 1 <= args.limit <= 500:
            parser.error("Use --limit between 1 and 500.")
        print(json.dumps(judge_pending(store, args.limit), indent=2))
    if args.calibrate:
        print(json.dumps(models.calibration(store.events()), indent=2))
    if args.judge_pending or args.calibrate:
        return
    if args.merge_local:
        import_once()
    try:
        httpd = create_server(args.port, store)
    except OSError:
        if args.port != 8766:
            raise
        httpd = create_server(0, store)
    with httpd:
        url = f"http://127.0.0.1:{httpd.server_port}/"
        print(f"FinLens is running at {url}  •  Press Ctrl+C to stop.", flush=True)
        if args.open:
            webbrowser.open(url)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
