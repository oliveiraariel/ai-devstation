#!/usr/bin/python3 -I
"""One index refresh and at most one reviewed, version-pinned APT transaction."""
import json
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent
ENV = dict(PATH='/usr/sbin:/usr/bin:/sbin:/bin', HOME='/root', LC_ALL='C.UTF-8',
           DEBIAN_FRONTEND='noninteractive')
APT = '/usr/bin/apt-get'


def send(**fields):
    print(json.dumps(fields), flush=True)


def report(**fields):
    send(progress=fields)


def read_request():
    signal.alarm(900)
    line = sys.stdin.buffer.readline(65537)
    signal.alarm(0)
    if not line:
        raise SystemExit(0)
    if len(line) > 65536 or not line.endswith(b'\n'):
        raise Stop('changed')
    return json.loads(line)


def selected(request, catalog):
    action = request['action']
    ids = request['ids']
    if action not in ('install', 'update', 'reinstall') or not isinstance(ids, list):
        raise Stop('changed')
    allowed = {name for key in ids for name in catalog[key]}
    if not allowed:
        raise Stop('changed')
    return action, allowed


def command(request, action, allowed):
    pins = request['pins']
    if not isinstance(pins, list) or not pins or len(pins) > len(allowed):
        raise Stop('changed')
    names = set()
    for pin in pins:
        match = re.fullmatch(r'([a-z0-9][a-z0-9.+-]*)=([0-9a-zA-Z.+:~-]+)', pin)
        if not match or match[1] not in allowed or match[1] in names:
            raise Stop('changed')
        names.add(match[1])
    flags = ['--no-remove']
    if action == 'reinstall':
        flags.append('--reinstall')
    args = [*flags, 'install', *pins]
    # Recheck the complete resolver output using the system configuration.
    preview = subprocess.run([APT, '-s', *args], cwd='/', env=ENV,
                             stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
    lines = preview.stdout.decode('utf8','replace').splitlines()
    changes = []
    for line in lines:
        if line.startswith(('Remv ', 'Purg ', 'E:')):
            raise Stop('changed')
        if line.startswith('Inst '):
            match = re.match(r'^Inst ([a-z0-9.+:-]+) (?:\[[^\]]+\] )?\(([0-9a-zA-Z.+:~-]+) ', line)
            if not match:
                raise Stop('changed')
            changes.append(match[1] + '=' + match[2])
    if preview.returncode or sorted(changes) != sorted(request['changes']) or not set(pins) <= set(changes):
        raise Stop('changed')
    return [APT, *APT_OPTIONS, '-o', 'APT::Status-Fd=1', '-y', *args]


def session():
    if os.geteuid() != 0 or len(sys.argv) != 2:
        raise SystemExit(1)
    os.chdir('/')
    catalog = json.loads((BASE / 'apt-catalog.json').read_text())
    # Resolve Python on the target distribution, not on the build host.
    interpreter = Path('/usr/bin/python3').resolve()
    if interpreter.parent == Path('/usr/bin') and re.fullmatch(r'python3[.][0-9]{1,2}', interpreter.name):
        catalog['python3'] = ['python3',interpreter.name,interpreter.name+'-minimal']
    action, allowed = selected(read_request(), catalog)
    if sys.argv[1] not in ('pt-'+action, 'en-'+action):
        raise Stop('changed')
    stream_operation([APT, *APT_OPTIONS, '-o', 'APT::Status-Fd=1', '--error-on=any', 'update'], 600)
    send(ready=True)
    stream_operation(command(read_request(), action, allowed), 3600)
    send(done=True)


# The packaging step appends the shared APT status parser before the entry point.
