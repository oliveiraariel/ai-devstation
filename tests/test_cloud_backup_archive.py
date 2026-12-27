"""Portable bundle tests using real GnuPG and disposable synthetic data."""
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'desktop/src-tauri/src'))
import cloud_backup_archive as cloud
import cloud_backup_crypto as crypto


@unittest.skipUnless(Path('/usr/bin/gpg').is_file(), 'GnuPG unavailable')
class PortableBackup(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.source = self.root / 'source'
        self.target = self.root / 'target'
        self.source.mkdir(mode=0o700)
        self.target.mkdir(mode=0o700)
        self.ident = 'a' * 32
        self.folder = self.source / self.ident
        self.folder.mkdir(mode=0o700)
        self.data = b'synthetic backup'
        (self.folder / 'openclaw.tar.gz').write_bytes(self.data)
        self.meta = {'id': self.ident, 'sha': hashlib.sha256(self.data).hexdigest(),
                     'size': len(self.data), 'home': '/home/example'}
        (self.folder / 'inventory.json').write_text(json.dumps(self.meta))
        self.encrypted = self.root / 'backup.gpg'

    def export(self):
        cloud.export_copy(self.folder, self.encrypted, 'recovery secret')

    def restore(self, password='recovery secret', verify=lambda path, meta: True):
        return cloud.import_copy(self.encrypted, self.target, password, verify_archive=verify)

    def test_roundtrip_and_no_overwrite(self):
        self.export()
        self.assertEqual(self.restore(), self.ident)
        target = self.target / self.ident
        self.assertEqual((target / 'openclaw.tar.gz').read_bytes(), self.data)
        self.assertEqual(json.loads((target / 'inventory.json').read_text()), self.meta)
        with self.assertRaisesRegex(cloud.ArchiveError, 'copy_exists'):
            self.restore()
        self.assertEqual((target / 'openclaw.tar.gz').read_bytes(), self.data)

    def test_wrong_password_never_creates_copy(self):
        self.export()
        with self.assertRaises(cloud.ArchiveError):
            self.restore('wrong')
        self.assertEqual(list(self.target.iterdir()), [])

    def test_refuses_corrupted_local_copy(self):
        (self.folder / 'openclaw.tar.gz').write_bytes(b'changed')
        with self.assertRaisesRegex(cloud.ArchiveError, 'invalid_copy'):
            self.export()
        self.assertFalse(self.encrypted.exists())

    def test_untrusted_tar_paths_rejected(self):
        tarpath = self.root / 'evil.tar'
        with tarfile.open(tarpath, 'w') as tar:
            for name, data in [('inventory.json', json.dumps(self.meta).encode()),
                               ('../openclaw.tar.gz', self.data)]:
                entry = tarfile.TarInfo(name)
                entry.size = len(data)
                tar.addfile(entry, io.BytesIO(data))
        crypto.transform(tarpath, self.encrypted, 'recovery secret')
        with self.assertRaisesRegex(cloud.ArchiveError, 'invalid_package'):
            self.restore()
        self.assertEqual(list(self.target.iterdir()), [])

    def test_native_verification_must_succeed_before_publication(self):
        self.export()
        with self.assertRaisesRegex(cloud.ArchiveError, 'native_verification_failed'):
            self.restore(verify=lambda path, meta: False)
        self.assertEqual(list(self.target.iterdir()), [])


if __name__ == '__main__':
    unittest.main()
