"""Isolated filesystem, real directory exchange and simulated service boundaries."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import types
import unittest
from unittest.mock import Mock,patch


class LocalBackup(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        a=self.a=types.ModuleType('adapter')
        for name in ('workspace','local_backup','shortcuts','install'):
            exec(Path('desktop/src-tauri/src',name+'.py').read_text(),a.__dict__)
        a.HOME=Path(temp.name).resolve()
        a.DATA=a.HOME/'data'
        a.ENV={'HOME':str(a.HOME),'PATH':'/usr/bin:/bin'}
        a.stack_root().mkdir(parents=True)
        a.gateway_config()
        self.state=a.HOME/'.openclaw'
        self.staged=a.HOME/'staged'
        shutil.copytree(self.state,self.staged)
        (self.state/'sample').write_text('current')
        (self.staged/'sample').write_text('old')
        for service in (a.GATE,a.ROOM):
            a.unit_path(service).parent.mkdir(parents=True,exist_ok=True)
            a.unit_path(service).write_text(a.unit_contents(service))
        for name in ('gateway_live','room_live','bridge_live','user_service'):
            setattr(a,name,Mock(return_value=True))
        a.backup_rpc=Mock(return_value=dict(status='ready',activeCount=0,suspensionId='lease'))
        a.backup_idle=Mock()
        self.original_run=a.run
        a.run=Mock(return_value='inactive')
        a.oc=Mock(return_value='')
        a.backup_create=Mock(return_value='preventive')

    def test_activation_keeps_previous_state_and_starts_services(self):
        a=self.a
        a.gateway_config(staged=self.staged)
        self.assertEqual(a.backup_activate(self.staged),'preventive')
        self.assertEqual((self.state/'sample').read_text(),'old')
        self.assertEqual((self.staged/'sample').read_text(),'current')
        a.backup_create.assert_called_once_with(preventive=True)
        self.assertEqual([c.args for c in a.user_service.call_args_list][1:],
            [('stop',a.ROOM),('stop',a.GATE),('start',a.GATE),('start',a.ROOM)])

    def test_rollback_after_activation(self):
        a=self.a
        a.bridge_live.return_value=False
        with self.assertRaisesRegex(a.Stop,'backup_reverted'):
            a.backup_activate(self.staged)
        self.assertEqual((self.state/'sample').read_text(),'current')
        self.assertEqual((self.staged/'sample').read_text(),'old')

    def test_recovery_failure_retains_both_trees(self):
        a=self.a
        a.backup_start=Mock(side_effect=a.Stop('workspace_service'))
        with self.assertRaisesRegex(a.Stop,'backup_recovery'):
            a.backup_activate(self.staged)
        self.assertTrue((self.state/'sample').is_file())
        self.assertTrue((self.staged/'sample').is_file())

    def test_busy_does_not_stop_services(self):
        a=self.a
        a.backup_rpc.return_value=dict(status='busy',activeCount=1)
        with self.assertRaisesRegex(a.Stop,'backup_busy'):
            a.backup_activate(self.staged)
        self.assertEqual(a.user_service.call_count,1)
        a.backup_create.assert_not_called()

    def test_task_started_during_admission_releases_lease(self):
        a=self.a
        a.backup_idle.side_effect=[None,a.Stop('backup_busy')]
        with self.assertRaisesRegex(a.Stop,'backup_busy'):
            a.backup_activate(self.staged)
        a.backup_rpc.assert_called_with('resume',{'suspensionId':'lease'})

    def test_failed_preventive_copy_leaves_state_untouched(self):
        a=self.a
        a.backup_create.side_effect=a.Stop('backup_space')
        with self.assertRaisesRegex(a.Stop,'backup_space'):
            a.backup_activate(self.staged)
        self.assertEqual((self.state/'sample').read_text(),'current')
        a.user_service.assert_any_call('start',a.GATE)

    def test_reject_other_user_external_and_version(self):
        a=self.a
        m=dict(uid=os.getuid(),home=str(a.HOME),external=[],version='2026.12.16')
        a.oc.return_value='OpenClaw 2026.12.16 (sample)'
        a.backup_compatible(m)
        for change in [dict(uid=-1),dict(home='/other'),dict(external=['/other']),dict(version='2026.12.15')]:
            with self.assertRaisesRegex(a.Stop,'backup_layout'):
                a.backup_compatible({**m,**change})

    def test_space_preflight(self):
        with patch('shutil.disk_usage',return_value=types.SimpleNamespace(free=5)):
            with self.assertRaisesRegex(self.a.Stop,'backup_space'):
                self.a.backup_space(self.state,10)

    def test_tampering_and_path_escape(self):
        a=self.a
        ident='b'*32
        folder=a.backup_root()/ident
        folder.mkdir()
        file=folder/'openclaw.tar.gz'
        file.write_bytes(b'archive')
        (folder/'inventory.json').write_text(json.dumps(dict(id=ident,sha=a.backup_hash(file))))
        file.write_bytes(b'corrupt')
        with self.assertRaisesRegex(a.Stop,'backup_failed'):
            a.local_backup('backup-restore:'+ident)
        with self.assertRaisesRegex(a.Stop,'selection'):
            a.local_backup('backup-verify:../outside')
        file.unlink()
        file.symlink_to(self.state/'sample')
        with self.assertRaisesRegex(a.Stop,'backup_failed'):
            a.backup_read(ident)
        self.assertEqual(a.backup_list()['invalid'],1)
        a.oc.assert_not_called()

    def test_private_folder_required(self):
        a=self.a
        a.backup_root().chmod(0o755)
        with self.assertRaisesRegex(a.Stop,'backup_private'):
            a.backup_root()

    def test_external_project_inventory(self):
        a=self.a
        repo=a.HOME/'Projetos/example'
        repo.mkdir(parents=True)
        def git(*args):
            subprocess.run(['git','-C',repo,*args],check=True,capture_output=True,env=a.ENV)
        git('init','-q')
        git('-c','user.name=Test','-c','user.email=test@example.invalid','commit','--allow-empty','-m','test')
        git('update-ref','refs/remotes/origin/main','HEAD')
        git('remote','add','origin','/unused')
        git('branch','--set-upstream-to=origin/main')
        git('-c','user.name=Test','-c','user.email=test@example.invalid','commit','--allow-empty','-m','second')
        (repo/'untracked').touch()
        a.run=self.original_run
        item,=a.backup_projects()
        self.assertEqual(item['path'],str(repo))
        self.assertEqual(len(item['revision']),12)
        self.assertTrue(item['dirty'])
        self.assertEqual(item['ahead'],1)
