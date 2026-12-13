"""Opt-in test on an isolated machine with both default loopback ports free."""
import json
import subprocess
import sys
from contextlib import ExitStack
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        assert self.headers.get('Authorization') is None
        calls.append(self.path)
        self.send_response(200 if self.path == '/api/health' else code)
        self.end_headers()
        self.wfile.write(b'{"ready":true,"ok":true,"ignored":"private-canary"}')


calls = []
with ExitStack() as stack:
    for port in (18789, 8787):
        server = stack.enter_context(HTTPServer(('127.0.0.1', port), Handler))
        Thread(target=server.serve_forever, daemon=True).start()
        stack.callback(server.shutdown)
    for code in (200, 503):
        calls.clear()
        result = subprocess.run([sys.argv[1], 'integrations', '--profile', 'adaptive', '--json'],
                                check=True, capture_output=True, timeout=35)
        assert calls == ['/readyz', '/api/health']
        assert b'canary' not in result.stdout + result.stderr
        data = {x['item']: x['state'] for x in json.loads(result.stdout)['checks']}
        assert data['gateway'] == ('passed' if code == 200 else 'unavailable')
        assert data['control-room'] == 'passed'
        assert data['github'] == 'deferred' and data['adaptive'] == 'needs_bridge'
        assert data['runtime'] != 'passed'
print('OK · local HTTP 200/503, privacy, no implicit GitHub or AI approval')
