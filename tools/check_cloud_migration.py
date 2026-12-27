"""Opt-in smoke test. Requires OpenClaw on PATH and /usr/bin/gpg, no GitHub login."""
from contextlib import closing
import json
import os
import sqlite3
from pathlib import Path
import shutil
import sys
import tempfile
import types

SRC = Path(__file__).resolve().parents[1] / 'desktop/src-tauri/src'
sys.path.insert(0, str(SRC))
from cloud_backup_archive import export_copy, import_copy


def adapter(home, cli):
    module = types.ModuleType('adapter')
    for name in ('workspace', 'model_providers', 'role_profiles', 'local_backup', 'cloud_backup_bridge', 'shortcuts', 'install'):
        exec((SRC / (name + '.py')).read_text(), module.__dict__)
    module.HOME = home
    module.DATA = home / '.local/share/ai-devstation'
    module.BIN = home / '.local/bin'
    module.BIN.mkdir(parents=True)
    (module.BIN / 'openclaw').symlink_to(cli)
    module.ENV = dict(HOME=str(home), PATH=os.environ['PATH'], OPENCLAW_TELEMETRY='0',
                      OPENCLAW_NO_AUTO_UPDATE='1', DO_NOT_TRACK='1')
    module.stack_root().mkdir(parents=True)
    module.gateway_config()
    return module


def main():
    cli = shutil.which('openclaw')
    if not cli:
        raise SystemExit('OpenClaw CLI required on PATH')
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp).resolve()
        source = adapter(root / 'origin', Path(cli).absolute())
        dest = adapter(root / 'destination', Path(cli).absolute())
        sample = Path('workspace/sample.txt')
        original = source.HOME / '.openclaw' / sample
        original.parent.mkdir(exist_ok=True)
        original.write_text('synthetic')
        print(source.oc('--version'))
        # A source with custom routes must not authorize paid accounts on another machine.
        cfg = source.HOME / '.openclaw/openclaw.json'
        data = json.loads(cfg.read_text())
        custom = source.profile_default()
        custom['routes']['chat'] = dict(model='fixture/source', thinking='low')
        source.profile_agents(data['agents'], custom)
        cfg.write_text(json.dumps(data))
        (original.parent / 'AGENTS.md').write_text(source.profile_policy())
        db_path = Path('workspace/project-fixture/history.sqlite')
        db_file = source.HOME / '.openclaw' / db_path
        db_file.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(db_file)) as db:
            db.execute('CREATE TABLE project_history (project_id TEXT, archived_at INTEGER)')
            db.execute("INSERT INTO project_history VALUES ('project-fixture', 1)")
            db.commit()
        ident = source.backup_create()
        package = root / 'backup.gpg'
        password = 'synthetic-example'
        export_copy(source.backup_root() / ident, package, password)
        received = import_copy(package, dest.backup_root(), password,
                               verify_archive=dest.cloud_service().verify_native)
        if received != ident:
            raise RuntimeError('Unexpected backup id')
        meta, archive = dest.backup_verify(ident)
        restored = dest.backup_stage(meta, archive, dest.backup_root() / 'stage', portable=True)
        if 'fixture/source' not in (restored / 'openclaw.json').read_text():
            raise RuntimeError('Missing custom profile fixture')
        with closing(sqlite3.connect((restored / db_path).as_uri() + '?mode=ro', uri=True)) as db:
            if db.execute('SELECT * FROM project_history').fetchall() != [('project-fixture', 1)]:
                raise RuntimeError('Missing or changed project history')
        dest.profile_restore(restored)
        dest.gateway_config(staged=restored)
        if (json.loads((restored / 'openclaw.json').read_text())['agents'] != dest.equilibrium_agents()
                or dest.active_profile() != 'equilibrio'
                or (restored / 'workspace/AGENTS.md').read_text() != dest.MAIN_POLICY):
            raise RuntimeError('A source route replaced the destination profile')
        if ((restored / sample).read_text() != 'synthetic'
                or str(source.HOME) in (restored / 'openclaw.json').read_text()
                or (dest.HOME / '.openclaw' / sample).exists()):
            raise RuntimeError('Migration failed')
        print('Migration verified in staging across two isolated homes. Services untouched.')


if __name__ == '__main__':
    main()
