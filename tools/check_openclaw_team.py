"""Isolated local smoke test with pinned sibling checkouts. No model calls."""
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import tempfile
import time
import types

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'desktop/src-tauri/src'


def adapter():
    api = types.ModuleType('adapter')
    for name in ('workspace', 'install'):
        exec((SRC / (name + '.py')).read_text(), api.__dict__)
    return api


def smoke(home, cli):
    env = dict(HOME=str(home), PATH=os.environ['PATH'], OPENCLAW_TELEMETRY='0',
               DO_NOT_TRACK='1', OPENCLAW_NO_AUTO_UPDATE='1', OPENCLAW_SKIP_CHANNELS='1',
               NO_PROXY='127.0.0.1,localhost')
    # This process must exit before the Gateway starts.
    prepare = ("import runpy,sys; api=runpy.run_path(sys.argv[1])['adapter'](); "
               "api.stack_root().mkdir(parents=True); api.gateway_config(); api.gateway_config()")
    subprocess.run([sys.executable, '-I', '-c', prepare, __file__], env=env, check=True)
    api = adapter()
    api.HOME = home
    api.DATA = home / '.local/share/ai-devstation'
    api.BIN = home / '.local/bin'
    api.BIN.mkdir(parents=True)
    (api.BIN / 'openclaw').symlink_to(cli)
    root = api.stack_root()
    for key in ('adaptive', 'skills'):
        repo = api.REPOS[key]
        dest = root / repo
        dest.mkdir()
        subprocess.run(['git', '-C', ROOT.parent / repo, 'checkout-index', '--all',
                        '--prefix=' + str(dest) + '/'], check=True)
        if api.tree_digest(dest) != api.PINNED[key][1]:
            raise ValueError('Unmatched source: ' + repo)
    py = root / api.REPOS['adaptive'] / '.venv/bin/python'
    py.parent.mkdir(parents=True)
    py.symlink_to(sys.executable)
    env.update(ADAPTIVE_LOCAL_GATEWAY='1', ADAPTIVE_ORCHESTRATOR_ROOT=str(py.parents[2]),
               ADAPTIVE_ORCHESTRATOR_PYTHON=str(py), ADAPTIVE_REVIEW_AGENT='reviewer',
               ARIEL_AGENT_SKILLS_ROOT=str(root / api.REPOS['skills']))
    api.ENV = env
    proc = subprocess.Popen([cli, 'gateway', 'run', '--bind', 'loopback', '--port', '18789'],
                            env=env, start_new_session=True,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            time.sleep(1)
            if proc.poll() is not None:
                raise RuntimeError('Gateway exited')
            with socket.socket() as sock:
                if not sock.connect_ex(('127.0.0.1', 18789)):
                    break
        else:
            raise RuntimeError('Gateway startup timed out')
        issues = api.team_report()
        if issues or not api.bridge_live() or proc.poll() is not None:
            raise RuntimeError(issues or 'Bridge or Gateway unavailable')
        print('Verified agents, skill assignments and authenticated Bridge')
    finally:
        if proc.poll() is None:
            os.killpg(proc.pid, signal.SIGTERM)
            try:
                proc.wait(timeout=25)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()


if __name__ == '__main__':
    if len(sys.argv) != 2 or not Path(sys.argv[1]).is_file():
        sys.exit("Provide the OpenClaw executable path")
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 18789))
    with tempfile.TemporaryDirectory() as tmp:
        smoke(Path(tmp), Path(sys.argv[1]).absolute())
