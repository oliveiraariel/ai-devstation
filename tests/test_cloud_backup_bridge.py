"""Bridge exercises the native verification boundary, not live OpenClaw."""
from pathlib import Path
import fcntl
import os
import re
import sys
import tempfile
import types
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'desktop/src-tauri/src'))


class CloudBridge(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.module = types.ModuleType('bridge')
        exec(Path('desktop/src-tauri/src/cloud_backup_bridge.py').read_text(), self.module.__dict__)
        self.module.DATA = Path(tmp.name) / 'state'
        self.module.os = os
        self.module.fcntl = fcntl
        self.module.re = re
        self.module.Stop = type('Stop', (Exception,), {})

    @patch('os.geteuid', return_value=1000)
    def test_schedule_keyring_is_bound_to_account_repository_and_tag(self, _):
        a = self.module
        tag = 'devstation-backup-' + 'a'*32
        a.GitHubCLI = Mock()
        a.GitHubCLI.return_value.account.return_value = 'owner'
        a.cloud_state = Mock(return_value=dict(account='owner', key='b'*32, repoId=42,
                             repository='owner/backups', history=[dict(tag=tag)]))
        service = Mock()
        service.list_backups.return_value = [dict(tag=tag), dict(tag='manual')]
        service.download.return_value = 'c'*32
        a.cloud_service = Mock(return_value=service)
        a.cloud_secret = Mock(return_value='synthetic-password')
        base = dict(login='owner', repository='owner/backups', repoId=42)
        listing = a.cloud_action(dict(base, op='list'))
        self.assertEqual([row['vault'] for row in listing['rows']], [True, False])
        self.assertNotIn('b'*32, str(listing))
        request = dict(base, op='download', tag=tag, useVault=True)
        for changes in (dict(login='other'), dict(repoId=43), dict(repository='owner/other'),
                        dict(tag='devstation-backup-'+'d'*32), dict(password='unexpected')):
            with self.assertRaises(a.Stop):
                a.cloud_action(dict(request, **changes))
        a.cloud_secret.assert_not_called()
        service.download.assert_not_called()
        self.assertEqual(a.cloud_action(request), {'id':'c'*32})
        a.cloud_secret.assert_called_once_with('lookup','b'*32)
        service.download.assert_called_once_with('owner/backups',42,tag,'synthetic-password')
        a.cloud_state.return_value = {}
        with self.assertRaisesRegex(a.Stop,'cloud_vault'):
            a.cloud_action(request)
        self.assertEqual(a.cloud_secret.call_count,1)

    def test_imported_copy_requires_matching_native_version(self):
        module = self.module
        module.backup_root = Mock(return_value=Path('/private'))
        module.backup_verify = Mock()
        module.backup_check = Mock(return_value={'runtimeVersion': '1.2.3'})
        service = module.cloud_service()
        self.assertTrue(service.verify_native(Path('/tmp/copy'), {'version': '1.2.3'}))
        self.assertFalse(service.verify_native(Path('/tmp/copy'), {'version': '9.0.0'}))
        module.backup_check.return_value = {}
        self.assertFalse(service.verify_native(Path('/tmp/copy'), {}))
        self.assertIs(service.verify_local, module.backup_verify)

    def test_upload_uses_verified_request_and_does_not_return_secret(self):
        service = Mock()
        service.upload.return_value = 'devstation-backup-' + 'a' * 32
        self.module.cloud_service = Mock(return_value=service)
        request = {'op':'upload', 'repository':'owner/backups', 'repoId':42,
                   'backupId':'a' * 32, 'password':'recovery-password'}
        with patch('os.geteuid', return_value=1000):
            result = self.module.cloud_action(request)
        service.upload.assert_called_once_with('owner/backups', 42, 'a' * 32, 'recovery-password')
        self.assertNotIn('password', str(result))

    def test_short_upload_password_and_invalid_repo_id_are_rejected(self):
        self.module.cloud_service = Mock()
        for request in ({'op':'upload','repository':'owner/repo','repoId':42,
                         'backupId':'a'*32,'password':'short'},
                        {'op':'list','repository':'owner/repo','repoId':True}):
            with patch('os.geteuid', return_value=1000):
                with self.assertRaisesRegex(self.module.Stop, 'selection'):
                    self.module.cloud_action(request)
        self.module.cloud_service.assert_not_called()

    def test_existing_copy_maps_to_safe_message(self):
        from cloud_backup_archive import ArchiveError
        service = Mock()
        service.download.side_effect = ArchiveError('copy_exists')
        self.module.cloud_service = Mock(return_value=service)
        with patch('os.geteuid', return_value=1000):
            with self.assertRaisesRegex(self.module.Stop, 'cloud_copy_exists'):
                self.module.cloud_action({'op':'download','repository':'owner/repo',
                                          'repoId':42,'tag':'t','password':'secret'})


if __name__ == '__main__':
    unittest.main()
