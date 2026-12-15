"""38A: single-owner loopback browser UI. No external service or candidate serving."""
import argparse
from contextlib import closing
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import socketserver
import sys
import uuid
try:
    from . import online_eval_shadow as shadow, build_eval_dashboard as dashboard
except ImportError:
    import online_eval_shadow as shadow
    import build_eval_dashboard as dashboard

ASSETS = Path(__file__).resolve().parent / 'finlens_ui_assets'
CSP = "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
MAX_BODY = 8192

class App:
    def __init__(self, root, db, baseline, candidate, provenance):
        self.root, self.db = root, db
        self.baseline, self.candidate, self.provenance = baseline, candidate, provenance
        self.session = uuid.uuid4().hex
        self.token = secrets.token_urlsafe(32)

    def ask(self, body):
        if not isinstance(body, dict) or set(body) != {'question'} or not isinstance(body['question'], str):
            raise ValueError('Provide a question as text.')
        q = body['question'].strip()
        if not 1 <= len(q) <= 1000:
            raise ValueError('Enter 1–1000 characters.')
        result = shadow.record(self.db, q, self.baseline, self.candidate, self.provenance, 'owner_session', self.session)
        # Explicit allowlist. No shadow data, trace or answer in browser response.
        b = result['displayed_result']
        return {'event_id': result['event_id'], 'status': b['status'], 'answer': b['answer'],
                'sources': b.get('sources', []), 'supporting_spans': b.get('supporting_spans', []),
                'latency_ms': result['baseline_latency_ms'], 'release_authorized': False}

    def snapshot(self):
        directory = self.root / dashboard.OUT
        paths = sorted((p for p in directory.glob('*/index.html') if re.fullmatch(r'\d{8}T\d{12}Z', p.parent.name)), reverse=True)
        if not paths:
            return None
        p = paths[0]
        if p.is_symlink() or p.parent.is_symlink() or p.stat().st_size > 2_000_000:
            raise ValueError('Dashboard snapshot unavailable.')
        return p.read_bytes()

class LocalServer(HTTPServer):
    # Avoid HTTPServer reverse DNS; all outbound Python socket operations remain blocked.
    def server_bind(self):
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address

class Handler(BaseHTTPRequestHandler):
    server_version = 'FinLensLocal/1.0'
    sys_version = ''
    def setup(self):
        super().setup()
        self.connection.settimeout(15)
    def log_message(self, *_):
        pass  # No raw access log or request content.
    def response(self, code, body, content_type='application/json; charset=utf-8', csp=CSP):
        self.send_response(code)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Content-Security-Policy', csp)
        self.end_headers()
        self.wfile.write(body)
    def json(self, code, value):
        self.response(code, json.dumps(value, ensure_ascii=False, allow_nan=False).encode())
    def allowed(self):
        return (self.headers.get_all('Host') == [f'127.0.0.1:{self.server.server_port}']
                and self.headers.get('Sec-Fetch-Site') not in ('cross-site','same-site'))
    def do_GET(self):
        if not self.allowed(): return self.json(403, {'error':'Local access only.'})
        app = self.server.app
        if self.path == '/':
            body = (ASSETS/'index.html').read_text(encoding='utf-8').replace('__TOKEN__', app.token).encode()
            return self.response(200, body, 'text/html; charset=utf-8')
        if self.path in ('/style.css','/app.js'):
            name = self.path[1:]
            return self.response(200, (ASSETS/name).read_bytes(), 'text/css; charset=utf-8' if name.endswith('.css') else 'text/javascript; charset=utf-8')
        if self.path == '/evaluation':
            try: body = app.snapshot()
            except (OSError,ValueError): body = None
            if body is None: return self.json(404, {'error':'Generate dashboard using build_eval_dashboard.py first.'})
            return self.response(200, body, 'text/html; charset=utf-8', "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
        return self.json(404, {'error':'Not found.'})
    def do_POST(self):
        app = self.server.app
        if not self.allowed() or self.headers.get('Origin') != f'http://127.0.0.1:{self.server.server_port}' or not secrets.compare_digest(self.headers.get('X-FinLens-Token','').encode('utf-8'), app.token.encode('ascii')):
            return self.json(403, {'error':'Local session required. Refresh the page.'})
        if self.path != '/api/ask': return self.json(404, {'error':'Not found.'})
        if self.headers.get_content_type() != 'application/json' or self.headers.get('Transfer-Encoding') or len(self.headers.get_all('Content-Length', [])) != 1:
            return self.json(400, {'error':'Invalid request.'})
        try: n = int(self.headers['Content-Length'])
        except (ValueError,TypeError): n = 0
        if not 1 <= n <= MAX_BODY: return self.json(400, {'error':'Request too large or empty.'})
        try: body = json.loads(self.rfile.read(n))
        except (ValueError,UnicodeError,OSError): return self.json(400, {'error':'Invalid JSON.'})
        try:
            if not isinstance(body,dict) or set(body) != {'question'} or not isinstance(body['question'],str) or not 1 <= len(body['question'].strip()) <= 1000:
                return self.json(400, {'error':'Enter a question of 1–1000 characters.'})
            result = app.ask(body)
        except Exception as exc:
            print('Local request failed: '+type(exc).__name__, file=sys.stderr, flush=True)
            # Fail closed. Never echo internal errors, file contents, or candidate output.
            return self.json(500, {'error':'Local answer could not be completed. Check the terminal or restart the app.'})
        return self.json(200, result)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--local-use-confirmed',action='store_true')
    p.add_argument('--log-local-content',action='store_true')
    p.add_argument('--port',type=int,default=8765)
    a = p.parse_args()
    if not (a.local_use_confirmed and a.log_local_content): p.error('Confirm local owner use and raw content logging.')
    if not 1024 <= a.port <= 65535: p.error('Choose port 1024–65535.')
    os.umask(0o077)
    os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1')
    sys.addaudithook(shadow.ret.emb.block_network)
    root = Path.cwd().resolve()
    try:
        with shadow.runtime(root) as (base,candidate,prov), closing(shadow.connect(root/shadow.DB,True)) as db:
            with LocalServer(('127.0.0.1',a.port),Handler) as server:
                server.app = App(root,db,base,candidate,prov)
                print(f'FinLens owner demo: http://127.0.0.1:{a.port}/',flush=True)
                print('Raw questions and both responses are logged locally. No secrets. Ctrl+C to stop.',flush=True)
                try: server.serve_forever()
                except KeyboardInterrupt: print('\nStopped.')
    except (ValueError,KeyError,TypeError,OSError,RuntimeError,ImportError,shadow.sqlite3.Error) as exc:
        p.exit(1,f'STOP: {exc}\n')
if __name__ == '__main__': main()
