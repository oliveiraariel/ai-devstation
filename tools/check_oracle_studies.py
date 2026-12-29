"""Opt-in Oracle Free comparison. Run on disposable, clean amd64 Mint VMs."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import platform
import re
import secrets
import shutil
import tempfile
import time

SRC = Path(__file__).resolve().parents[1] / 'desktop/src-tauri/src'
SETUP = """
create table ds_probe (n number);
create view ds_values as select n from ds_probe;
create or replace function ds_inc(x number) return number is
begin return x+1; end;
/
create or replace trigger ds_before before insert on ds_probe for each row
begin :new.n := ds_inc(:new.n); end;
/
create or replace procedure ds_write is
begin insert into ds_probe values(41); end;
/
begin ds_write; end;
/
commit;
"""
CHECK = """
select 'DS_PASS' from ds_values where n=42
and (select count(*) from employees)=107
and (select count(*) from user_objects where object_name in
('DS_INC','DS_WRITE','DS_BEFORE','DS_VALUES') and status='VALID')=4;
"""


def probe(app, setup=False):
    text = ('whenever sqlerror exit failure rollback\n'
            'connect HR/"hr"@//127.0.0.1:1521/FREEPDB1\n'
            'set heading off feedback off echo off\n'
            + (SETUP if setup else '') + CHECK + '\nexit\n')
    out = app.run(app.POD, 'exec', '-i', app.ORACLE, 'sqlplus', '-L', '-s',
                  '/nolog', data=text)
    if 'DS_PASS' not in out.split() or re.search(r'(ORA|SP2|PLS)-\d+', out):
        raise RuntimeError('HR SQL/PLSQL validation failed')


def compare(edition, folder):
    spec = importlib.util.spec_from_file_location('installer', SRC / 'install.py')
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    app.DATA = folder
    app.HR_BUNDLE = {p.stem: p.read_text() for p in (SRC / 'hr').glob('*.sql')}
    token = secrets.token_hex(6)
    app.ORACLE = 'ds-lab-' + token
    tag = '23.26.3.0' + ('-lite' if edition == 'lite' else '') + '-amd64'
    image = 'container-registry.oracle.com/database/free:' + tag
    metrics = {'tag': tag}

    def pod(*args, **kwargs):
        return app.run(app.POD, *args, **kwargs)

    def measure(key, action):
        start = time.monotonic()
        result = action()
        metrics[key] = round(time.monotonic() - start, 2)
        return result

    measure('pull_s', lambda: pod('pull', image, seconds=2400))
    info = json.loads(pod('image', 'inspect', image))[0]
    metrics.update(image_id=info['Id'], image_bytes=info['Size'])
    secret, volume = 'devstation-' + token, 'devstation-data-' + token
    pod('secret', 'create', secret, '-', data='Ds9' + secrets.token_hex(12))
    try:
        pod('volume', 'create', volume)
        try:
            def start():
                app.start_database(token, info['Id'], lite=edition=='lite')
                app.oracle(app.DBFREE)
            try:
                measure('startup_s', start)
                measure('hr_s', lambda: app.oracle(app.HR))
                probe(app, True)
                probe(app)
                metrics['stats'] = pod('stats', '--no-stream', '--format',
                                       '{{.MemUsage}} {{.CPU}}', app.ORACLE, optional=True)
                pod('stop', '-t', '120', app.ORACLE, seconds=160)
                measure('restart_s', lambda: app.oracle(app.DBFREE))
                app.wait_hr_listener()
                app.oracle(app.HR)
                probe(app)
                metrics['persistence'] = 'passed'
            finally:
                pod('rm', '-f', '--ignore', app.ORACLE)
        finally:
            pod('volume', 'rm', volume)
    finally:
        pod('secret', 'rm', secret)
        print(json.dumps(metrics), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('edition', choices=['full', 'lite'])
    parser.add_argument('--disposable-vm', action='store_true', required=True)
    args = parser.parse_args()
    if (not os.access('/usr/bin/podman', os.X_OK) or platform.machine() != 'x86_64'
            or not os.getuid() or shutil.disk_usage(Path.home()).free < 15 * 1024**3):
        parser.error('Requires rootless Podman, x86_64 and 15 GiB free')
    with tempfile.TemporaryDirectory() as tmp:
        compare(args.edition, Path(tmp))
