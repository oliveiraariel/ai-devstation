"""Bridge exercises the native verification boundary, not live OpenClaw."""
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'desktop/src-tauri/src'))


class CloudBridge(unittest.TestCase):
    def test_imported_copy_requires_matching_native_version(self):
        module = types.ModuleType('bridge')
        exec(Path('desktop/src-tauri/src/cloud_backup_bridge.py').read_text(), module.__dict__)
        module.backup_root = Mock(return_value=Path('/private'))
        module.backup_verify = Mock()
        module.backup_check = Mock(return_value={'runtimeVersion': '1.2.3'})
        service = module.cloud_service()
        self.assertTrue(service.verify_native(Path('/tmp/copy'), {'version': '1.2.3'}))
        self.assertFalse(service.verify_native(Path('/tmp/copy'), {'version': '9.0.0'}))
        module.backup_check.return_value = {}
        self.assertFalse(service.verify_native(Path('/tmp/copy'), {}))
        self.assertIs(service.verify_local, module.backup_verify)


if __name__ == '__main__':
    unittest.main()
