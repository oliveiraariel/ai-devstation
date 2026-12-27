"""Encrypted file transport for OpenClaw backups, not a cloud service.

GnuPG owns the cryptographic format and operations. This module deliberately
does not manage credentials, schedule jobs, or contact GitHub.
"""
import os
from pathlib import Path
import stat
import subprocess
import tempfile


class CryptoError(Exception):
    pass


def transform(source, destination, passphrase, *, decrypt=False, gpg='/usr/bin/gpg'):
    """Encrypt or decrypt a regular file without replacing an existing result.

    A partial plaintext may exist in a private temporary directory during
    decryption. It is removed on failure and published only on success. The
    caller is responsible for securely selecting source and destination paths.
    """
    source, destination = Path(source), Path(destination)
    if (not isinstance(passphrase, str) or not passphrase or
            any(c in passphrase for c in ('\n', '\r', '\0'))):
        raise CryptoError('invalid_passphrase')
    try:
        if not stat.S_ISREG(source.lstat().st_mode) or source.is_symlink():
            raise CryptoError('invalid_source')
        if not destination.parent.is_dir() or destination.parent.is_symlink():
            raise CryptoError('invalid_destination')
        if os.path.lexists(destination):
            raise CryptoError('destination_exists')
        with tempfile.TemporaryDirectory(prefix='.devstation-crypto-', dir=destination.parent) as tmp, \
                tempfile.TemporaryDirectory(prefix='ds-gpg-', dir='/tmp') as keydir:
            os.chmod(tmp, 0o700)
            home = Path(keydir) / 'gnupg'
            home.mkdir(mode=0o700)
            output = Path(tmp) / 'result'
            args = [gpg, '--no-options', '--homedir', str(home), '--batch', '--yes',
                    '--no-tty', '--pinentry-mode', 'loopback', '--passphrase-fd', '0',
                    '--no-symkey-cache', '--output', str(output)]
            if decrypt:
                args += ['--status-fd', '1', '--max-output', '2147483648', '--decrypt', '--', str(source)]
            else:
                args += ['--symmetric', '--cipher-algo', 'AES256', '--s2k-mode', '3',
                         '--s2k-digest-algo', 'SHA256', '--s2k-count', '65011712',
                         '--compress-algo', 'none', '--force-mdc', '--', str(source)]
            result = subprocess.run(args, input=(passphrase+'\n').encode('utf-8'),
                                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                    timeout=1800, check=False,
                                    env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C'})
            if result.returncode or not output.is_file() or output.is_symlink():
                raise CryptoError('crypto_failed')
            if decrypt and not {b'[GNUPG:] GOODMDC', b'[GNUPG:] DECRYPTION_OKAY'}.issubset(result.stdout.splitlines()):
                raise CryptoError('crypto_failed')
            output.chmod(0o600)
            # Hard-link publication is atomic and cannot overwrite an existing file.
            try:
                os.link(output, destination, follow_symlinks=False)
            except FileExistsError as exc:
                raise CryptoError('destination_exists') from exc
    except CryptoError:
        raise
    except (OSError, subprocess.SubprocessError, UnicodeError) as exc:
        raise CryptoError('crypto_failed') from exc
