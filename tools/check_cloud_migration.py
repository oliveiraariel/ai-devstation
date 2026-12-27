"""Opt-in smoke test. Requires OpenClaw on PATH and /usr/bin/gpg, no GitHub login."""
import os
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
    for name in ('workspace', 'local_backup', 'cloud_backup_bridge', 'shortcuts', 'install'):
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
        dest.gateway_config(staged=restored)
        if ((restored / sample).read_text() != 'synthetic'
                or str(source.HOME) in (restored / 'openclaw.json').read_text()
                or (dest.HOME / '.openclaw' / sample).exists()):
            raise RuntimeError('Migration failed')
        print('Migration verified in staging across two isolated homes. Services untouched.')


if __name__ == '__main__':
    main()
