"""The coordinator never uploads before the native local verifier runs."""
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'desktop/src-tauri/src'))
from cloud_backup_service import CloudBackupService


class CloudCoordinator(unittest.TestCase):
    def setUp(self):
        self.local = Mock()
        self.native = Mock(return_value=True)
        self.service = CloudBackupService(Path('/private'), self.local, self.native)

    def test_upload_verifies_local_backup_before_remote_operation(self):
        self.local.return_value = ({'id': 'a' * 32}, Path('/private/copy/openclaw.tar.gz'))
        with patch('cloud_backup_service.Repository') as repo:
            self.service.upload('user/repo', 42, 'a' * 32, 'secret')
        self.local.assert_called_once_with('a' * 32)
        repo.return_value.upload.assert_called_once_with(Path('/private/copy'), Path('/private'), 'secret')

    def test_failed_local_verification_prevents_any_remote_call(self):
        self.local.side_effect = ValueError('corrupted')
        with patch('cloud_backup_service.Repository') as repo:
            with self.assertRaises(ValueError):
                self.service.upload('user/repo', 42, 'a' * 32, 'secret')
            repo.assert_not_called()

    def test_download_passes_native_validation_callback(self):
        with patch('cloud_backup_service.Repository') as repo:
            self.service.download('user/repo', 42, 'tag', 'secret')
        repo.return_value.download.assert_called_once_with(
            'tag', Path('/private'), 'secret', verify_archive=self.native)


if __name__ == '__main__':
    unittest.main()
