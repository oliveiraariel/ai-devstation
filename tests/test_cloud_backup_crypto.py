"""Exercise GnuPG on isolated synthetic files; never uses the user's keyring."""
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest


spec = importlib.util.spec_from_file_location('cloud_backup_crypto',
    Path(__file__).resolve().parents[1] / 'desktop/src-tauri/src/cloud_backup_crypto.py')
crypto = importlib.util.module_from_spec(spec)
spec.loader.exec_module(crypto)


@unittest.skipUnless(Path('/usr/bin/gpg').is_file(), 'GnuPG unavailable')
class CloudBackupCrypto(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.plain = self.root / 'source'
        self.plain.write_bytes(b'Example private backup\x00' * 128)
        self.encrypted = self.root / 'encrypted.gpg'
        self.password = 'example recovery password'

    def test_roundtrip_and_private_permissions(self):
        crypto.transform(self.plain, self.encrypted, self.password)
        self.assertNotIn(b'Example private backup', self.encrypted.read_bytes())
        dest = self.root / 'restored'
        crypto.transform(self.encrypted, dest, self.password, decrypt=True)
        self.assertEqual(dest.read_bytes(), self.plain.read_bytes())
        self.assertEqual(dest.stat().st_mode & 0o777, 0o600)

    def test_wrong_password_and_truncation_never_publish_plaintext(self):
        crypto.transform(self.plain, self.encrypted, self.password)
        dest = self.root / 'restored'
        with self.assertRaises(crypto.CryptoError):
            crypto.transform(self.encrypted, dest, 'incorrect', decrypt=True)
        self.assertFalse(dest.exists())
        raw = self.encrypted.read_bytes()
        self.encrypted.write_bytes(raw[:-20])
        with self.assertRaises(crypto.CryptoError):
            crypto.transform(self.encrypted, dest, self.password, decrypt=True)
        self.assertFalse(dest.exists())

    def test_modified_ciphertext_never_publishes_plaintext(self):
        crypto.transform(self.plain, self.encrypted, self.password)
        blob = bytearray(self.encrypted.read_bytes())
        blob[len(blob) // 2] ^= 1
        self.encrypted.write_bytes(blob)
        dest = self.root / 'restored'
        with self.assertRaises(crypto.CryptoError):
            crypto.transform(self.encrypted, dest, self.password, decrypt=True)
        self.assertFalse(dest.exists())

    def test_no_overwrite_or_symlink_source(self):
        dest = self.root / 'existing'
        dest.write_bytes(b'keep')
        with self.assertRaisesRegex(crypto.CryptoError, 'destination_exists'):
            crypto.transform(self.plain, dest, self.password)
        self.assertEqual(dest.read_bytes(), b'keep')
        link = self.root / 'link'
        link.symlink_to(self.plain)
        with self.assertRaisesRegex(crypto.CryptoError, 'invalid_source'):
            crypto.transform(link, self.encrypted, self.password)

    def test_invalid_password_not_sent_to_process(self):
        for password in ('', 'foo\nbar', 'foo\0bar'):
            with self.assertRaisesRegex(crypto.CryptoError, 'invalid_passphrase'):
                crypto.transform(self.plain, self.encrypted, password)
        self.assertFalse(self.encrypted.exists())


if __name__ == '__main__':
    unittest.main()
