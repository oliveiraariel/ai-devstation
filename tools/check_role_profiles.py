"""Isolated manual integration check. Requires the pinned Adaptive and OpenClaw."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import tempfile
import threading
import time
import types
from unittest.mock import Mock, patch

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


def exercise(server, home, cli):
    from application.role_routes import active_revision, load_routes
    from domain.resource_configuration import ResourceConfiguration
    from domain.task_package import TaskPackage
    from infrastructure.openclaw_adapter import OpenClawAdapter
    from infrastructure.openclaw_gateway_client import GatewayConfig, OpenClawGatewayClient

    adapter = types.ModuleType('adapter')
    for module in ('workspace', 'role_profiles', 'shortcuts', 'install'):
        exec((SRC / (module+'.py')).read_text(), adapter.__dict__)
    adapter.HOME = home
    adapter.DATA = home/'.local/share/ai-devstation'
    adapter.BIN = Path(cli).absolute().parent
    adapter.ENV = os.environ.copy()
    adapter.stack_root().mkdir(parents=True)
    adapter.ASTRA = 'fixturea/example'
    adapter.gateway_config()
    config = home/'.openclaw/openclaw.json'
    cfg = json.loads(config.read_text())
    providers = {}
    for name in ('fixturea', 'fixtureb', 'fixturec'):
        providers[name] = dict(baseUrl=f'http://127.0.0.1:{server.server_port}/{name}/v1',
                               apiKey='dummy-'+name, api='openai-completions',
                               models=[dict(id='example', name='Example')])
    cfg['models'] = dict(mode='replace', providers=providers)
    config.write_text(json.dumps(cfg))
    token = (config.parent/'secrets/adaptive-gateway-token.txt').read_text()
    client = OpenClawGatewayClient(GatewayConfig(token=token))
    procs = []

    def stop(_):
        if procs and procs[-1].poll() is None:
            os.killpg(procs[-1].pid, signal.SIGTERM)
            procs[-1].wait(timeout=45)

    def start(_):
        proc = subprocess.Popen([cli, 'gateway', 'run', '--bind', 'loopback', '--port', '18789'],
                                start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        procs.append(proc)
        for _ in range(60):
            time.sleep(1)
            if proc.poll() is not None:
                raise RuntimeError('Gateway stopped')
            try:
                if client.check_health():
                    return
            except Exception:
                continue
        raise RuntimeError('Gateway unavailable')

    # The temporary environment has no managed systemd units, installer or Bridge.
    for name in ('engine_ready', 'own_unit', 'configure_equilibrium', 'gateway_idle'):
        setattr(adapter, name, Mock(return_value=True))
    (adapter.stack_root()/'adaptive.sha').write_text(adapter.PINNED['adaptive'][1])
    adapter.gateway_stop = stop
    adapter.gateway_start = start
    adapter.gateway_live = adapter.bridge_live = client.check_health
    try:
        start(False)
        print('Gateway ready, checking activation', flush=True)
        item = adapter.profile_default()
        item['name'] = 'Fixture'
        for role, route in item['routes'].items():
            provider = {'worker2':'fixtureb', 'worker3':'fixturec'}.get(role, 'fixturea')
            route.update(model=provider+'/example', thinking='off')
        key = adapter.profile_action(dict(op='save', data=dict(profile=item)))['selected']
        adapter.profile_action(dict(op='activate', data=dict(profile=item, id=key, authorized=True)))
        if (adapter.active_profile() != key or load_routes(active_revision()) != item['routes']
                or server.calls):
            raise RuntimeError('Profile mismatch or inference before dispatch')
        print('Activation verified, checking concurrent dispatch', flush=True)
        runtime = OpenClawAdapter(client, equilibrio=True, route_revision=active_revision())

        def submit(i):
            task = TaskPackage(task_id=f'task-{i}', work_unit_id=f'unit-{i}', objective='Say OK',
                               orchestration_id='fixture', expected_output=('OK',),
                               acceptance_criteria=('OK',), configuration=ResourceConfiguration(agent='executor'))
            execution = runtime.submit(task)
            run = client._get_run(execution.external_id)
            receipt = client._wait_for_result(run.run_id)
            verified = client._verify_route(run, receipt)
            role = verified['verified_role']
            if receipt.get('status') != 'ok' or item['routes'][role]['model'] != verified['verified_model']:
                raise RuntimeError('Wrong model or missing response')
            print(role, verified['verified_model'], flush=True)
            return role

        with ThreadPoolExecutor(3) as pool:
            roles = set(pool.map(submit, range(3)))
        if (roles != {'worker1','worker2','worker3'} or len(server.calls) != 3 or
                {path.split('/')[1] for path, model, valid in server.calls
                 if model == 'example' and valid} != set(providers)):
            raise RuntimeError('Unexpected endpoint, model or credential')
        project = config.parent / 'workspace' / 'project-fixture'
        project.mkdir()
        marker = project / 'README.md'
        marker.write_text('synthetic')
        stop(False)
        before = config.read_bytes()
        start(False)
        adapter.profile_check(item, adapter.profile_catalog())
        if (adapter.active_profile() != key or load_routes(active_revision()) != item['routes']
                or marker.read_text() != 'synthetic' or len(server.calls) != 3
                or config.read_bytes() != before):
            raise RuntimeError('Unexpected configuration, project, profile or traffic after restart')
        print('Gateway restart verified', flush=True)
    finally:
        stop(False)


if __name__ == '__main__':
    cli = shutil.which('openclaw')
    if not cli:
        raise SystemExit('Install OpenClaw on PATH')
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 18789))
    with tempfile.TemporaryDirectory() as tmp, ThreadingHTTPServer(('127.0.0.1', 0), Endpoint) as server:
        server.calls = []
        server.code = 200
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            # Only this short-lived test process and its own Gateway see this environment.
            with patch.dict(os.environ, dict(
                    HOME=tmp, PATH=os.environ['PATH'], OPENCLAW_TELEMETRY='0', DO_NOT_TRACK='1',
                    OPENCLAW_NO_AUTO_UPDATE='1', OPENCLAW_SKIP_CHANNELS='1',
                    NO_PROXY='127.0.0.1,localhost'), clear=True):
                exercise(server, Path(tmp), cli)
        finally:
            server.shutdown()
