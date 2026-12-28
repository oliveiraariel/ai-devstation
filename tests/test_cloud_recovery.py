"""Offline scheduling and selective Git recovery with synthetic files."""
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import Mock, patch

SRC = Path(__file__).resolve().parents[1] / 'desktop/src-tauri/src'
sys.path.insert(0, str(SRC))


class CloudRecovery(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        a = self.a = types.ModuleType('adapter')
        for module in ('workspace', 'local_backup', 'cloud_backup_bridge', 'shortcuts', 'install'):
            exec((SRC / (module + '.py')).read_text(), a.__dict__)
        a.HOME = Path(temp.name).resolve()
        a.ENV = {'HOME': str(a.HOME), 'PATH': '/usr/bin:/bin'}
        a.DATA = a.HOME / 'data'
        a.DATA.mkdir()
        a.CLOUD_BINARY = '/usr/bin/true'
        a.user_service = Mock(return_value=True)
        self.password = 'test-only-password'
        self.vault = a.cloud_secret
        a.cloud_secret = Mock(return_value=self.password)
        self.repo = Mock(repository_id=21, last_digest='a'*64)
        self.repo.name = 'test/backup'
        self.repo.cli.account.return_value = 'test'
        self.repo.upload.return_value = 'devstation-backup-' + '1'*32
        a.Repository = Mock(return_value=self.repo)
        a.backup_create = Mock(return_value='id')
        a.backup_verify = Mock(return_value=({}, a.HOME / 'copy' / 'openclaw.tar.gz'))

    def test_schedule_and_disable(self):
        a = self.a
        a.schedule_set(self.repo, 7, 3, self.password)
        key = a.cloud_state()['key']
        a.cloud_secret.assert_any_call('store', key, self.password)
        self.assertIn('OnCalendar=weekly', a.unit_path(a.CLOUD_TIMER).read_text())
        self.assertIn(' --cloud-due', a.unit_path(a.CLOUD_UNIT).read_text())
        self.assertEqual(a.scheduled_backup()['result'], 'ok')
        self.assertEqual(a.cloud_state()['history'][0]['digest'], self.repo.last_digest)
        self.repo.prune.assert_called_once()
        for file in a.HOME.rglob('*'):
            if file.is_file():
                self.assertNotIn(self.password, file.read_text())
        self.assertEqual(a.schedule_off(), {})
        a.cloud_secret.assert_called_with('clear', key)
        self.assertFalse(a.unit_path(a.CLOUD_TIMER).exists())
        self.assertFalse(a.unit_path(a.CLOUD_UNIT).exists())

    def test_failed_enable_rolls_back(self):
        a = self.a
        a.user_service.return_value = False
        with self.assertRaisesRegex(a.Stop, 'cloud_schedule'):
            a.schedule_set(self.repo, 1, 0, self.password)
        self.assertFalse(a.cloud_state())
        self.assertEqual(a.cloud_secret.call_args.args[0], 'clear')
        self.assertFalse(a.unit_path(a.CLOUD_TIMER).exists())
        self.assertFalse(a.unit_path(a.CLOUD_UNIT).exists())

    def test_changed_account_and_failed_upload_never_prune(self):
        a = self.a
        a.schedule_set(self.repo, 1, 7, self.password)
        self.repo.cli.account.return_value = 'other'
        with self.assertRaisesRegex(a.Stop, 'cloud_schedule'):
            a.scheduled_backup()
        a.backup_create.assert_not_called()
        self.repo.cli.account.return_value = 'test'
        self.repo.upload.side_effect = OSError()
        with self.assertRaisesRegex(a.Stop, 'cloud_schedule'):
            a.scheduled_backup()
        self.assertEqual(a.schedule_status()['result'], 'failed')
        self.assertEqual(a.cloud_state()['history'], [])
        self.repo.prune.assert_not_called()

    def test_vault_uses_stdin(self):
        a = self.a
        a.run = Mock(return_value='')
        self.vault('store', 'id', self.password)
        self.assertNotIn(self.password, a.run.call_args.args)
        self.assertEqual(a.run.call_args.kwargs['data'], self.password)

    def test_unsafe_inventory_entries_ignored(self):
        a = self.a
        a.backup_verify.return_value = ({'projects': [
            dict(github=s, commit='a'*40) for s in ['person/..', 'bad@host/repo', '../bad']
        ]}, None)
        self.assertEqual(a.project_details('id'), [])
        with self.assertRaisesRegex(a.Stop, 'selection'):
            a.recover_project('id', 0)

    def test_clone_selected_commit_then_refuse_overwrite(self):
        a = self.a
        source = a.HOME / 'Projetos' / 'source'
        source.mkdir(parents=True)
        def git(*args):
            return subprocess.check_output(['/usr/bin/git', *args], cwd=source,
                env={**a.ENV, 'GIT_CONFIG_NOSYSTEM': '1'}, stderr=subprocess.PIPE).decode().strip()
        git('init', '-q')
        git('remote', 'add', 'origin', 'git@github.com:person/example.git')
        for value in ('first', 'second'):
            (source / 'note').write_text(value)
            git('add', 'note')
            git('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', 'commit', '-qm', value)
            if value == 'first':
                projects = a.backup_projects()
        self.assertEqual(projects[0]['github'], 'person/example')
        a.backup_verify.return_value = (dict(projects=projects), None)
        real_run = subprocess.run
        def offline(args, **kwargs):
            if 'clone' in args:
                self.assertEqual(args[-2], 'https://github.com/person/example.git')
                args[-2] = str(source)
                kwargs['env']['GIT_ALLOW_PROTOCOL'] = 'file'
            return real_run(args, **kwargs)
        with patch('subprocess.run', side_effect=offline):
            a.recover_project('id', 0)
            target = source.parent / 'example' / 'note'
            self.assertEqual(target.read_text(), 'first')
            target.write_text('local edit')
            with self.assertRaisesRegex(a.Stop, 'cloud_project'):
                a.recover_project('id', 0)
            self.assertEqual(target.read_text(), 'local edit')

    def test_portable_catalog_only_accepts_original_direct_children(self):
        a = self.a
        row = dict(github='person/example', commit='a'*40, branch='main', dirty=False, ahead=0)
        data = dict(home='/home/old', projects=[
            dict(row, path='/home/old/Projetos/Minha Pasta'),
            dict(row, path='/home/old/Projetos/../outside'),
            dict(row, path='/home/old/Projetos/.hidden'),
            dict(path='/home/old/Projetos/manual')])
        a.backup_verify.return_value = (data, None)
        result = a.project_inventory('id')
        self.assertEqual(result['unavailable'], ['manual'])
        self.assertEqual([x['folder'] for x in result['projects']], ['Minha Pasta','example','example'])
        self.assertEqual(result['projects'][0]['branch'], 'main')
        self.assertNotIn('/home/old', str(result))
        target = a.HOME/'Projetos'/'Minha Pasta'
        target.mkdir(parents=True)
        self.assertTrue(a.project_inventory('id')['projects'][0]['occupied'])

    def test_changed_inventory_is_rejected_before_any_download(self):
        a = self.a
        row = dict(github='person/example', commit='a'*40)
        a.backup_verify.return_value = (dict(projects=[row]), None)
        expected = a.project_details('id')[0]
        with patch('subprocess.run') as command:
            for key, value in [('commit','b'*40), ('github','other/example'), ('folder','another')]:
                with self.assertRaisesRegex(a.Stop, 'selection'):
                    a.recover_project('id', 0, {**expected,key:value})
            command.assert_not_called()
