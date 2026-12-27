"""Opt-in OpenClaw integration check with synthetic localhost endpoints and no account."""
import json
import os
from pathlib import Path
import shutil
import tempfile
import threading
import types
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SRC = Path(__file__).resolve().parents[1] / 'desktop/src-tauri/src'


class Endpoint(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        provider = self.path.split('/')[1]
        authenticated = self.headers.get('Authorization') == 'Bearer dummy-'+provider
        self.server.calls.append((self.path, req['model'], authenticated))
        self.send_response(self.server.code)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        if self.server.code != 200:
            error = {401: 'invalid api key', 429: 'rate limit exceeded', 503: 'service unavailable'}
            reply = dict(error=dict(message=error[self.server.code]))
        else:
            reply = dict(id='chatcmpl-example', object='chat.completion', created=123456,
                         model=req['model'], usage=dict(prompt_tokens=1, completion_tokens=1, total_tokens=2),
                         choices=[dict(index=0, message=dict(role='assistant', content='OK'), finish_reason='stop')])
        self.wfile.write(json.dumps(reply).encode())


def exercise(server, home):
    cli = shutil.which('openclaw')
    if not cli:
        raise SystemExit('OpenClaw is required on PATH')
    base = home / '.openclaw'
    base.mkdir(mode=0o700)
    providers = {}
    for name in ('fixturea', 'fixtureb'):
        providers[name] = dict(baseUrl=f'http://127.0.0.1:{server.server_port}/{name}/v1',
                               apiKey='dummy-'+name, api='openai-completions',
                               models=[dict(id='example', name='Example')])
    cfg = dict(agents=dict(defaults=dict(model=dict(primary='fixturea/example', fallbacks=['fixtureb/example']))),
               models=dict(mode='replace', providers=providers))
    (base / 'openclaw.json').write_text(json.dumps(cfg))
    adapter = types.ModuleType('adapter')
    for name in ('workspace', 'model_providers', 'shortcuts', 'install'):
        exec((SRC / (name+'.py')).read_text(), adapter.__dict__)
    adapter.HOME = home
    adapter.BIN = Path(cli).absolute().parent
    adapter.ENV = dict(HOME=str(home), PATH=os.environ['PATH'], OPENCLAW_TELEMETRY='0',
                       DO_NOT_TRACK='1', OPENCLAW_NO_AUTO_UPDATE='1', NO_PROXY='127.0.0.1,localhost')
    adapter.own_unit = lambda _: False
    server.calls = []
    server.code = 200
    print(adapter.oc('--version'))
    snapshot = adapter.provider_action('providers')
    ids = {row['provider'] for row in snapshot['providers'] if row['configured']}
    keys = {row['key'] for row in snapshot['models']}
    if (server.calls or not set(providers).issubset(ids) or 'dummy-' in json.dumps(snapshot)
            or not all(name+'/example' in keys for name in providers)):
        raise RuntimeError('Unexpected inventory, credentials or traffic')
    print('Inventory verified without sending a prompt')
    for name, code in [('fixturea', 200), ('fixtureb', 200), ('fixturea', 401),
                       ('fixtureb', 429), ('fixturea', 503)]:
        server.code = code
        server.calls.clear()
        result = adapter.provider_action('provider-probe:'+name)
        print(name, code, result['results'], len(server.calls))
        if not server.calls or any(not valid or not path.startswith('/'+name+'/') or model != 'example'
                                   for path, model, valid in server.calls):
            raise RuntimeError('Unexpected endpoint, credential or model')
        expected = {200:'ok', 401:'auth', 429:'rate_limit', 503:'unavailable'}[code]
        if not result['results'] or any(row['status'] != expected for row in result['results']):
            raise RuntimeError('Incorrect probe verdict')


if __name__ == '__main__':
    with ThreadingHTTPServer(('127.0.0.1', 0), Endpoint) as server, tempfile.TemporaryDirectory() as tmp:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            exercise(server, Path(tmp))
        finally:
            server.shutdown()
