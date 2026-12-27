"""Prepare and validate a portable, encrypted copy of a local backup.

Callers must also invoke the native OpenClaw verification and apply its
compatibility checks before any activation. No network or service action occurs.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tarfile
import tempfile

from cloud_backup_crypto import CryptoError, transform


class ArchiveError(Exception):
    pass


def _hash(path):
    digest = hashlib.sha256()
    with path.open('rb') as f:
        for part in iter(lambda: f.read(1024 * 1024), b''):
            digest.update(part)
    return digest.hexdigest()


def _validate_metadata(meta):
    if not isinstance(meta, dict):
        raise ArchiveError('invalid_inventory')
    ident, digest, size = meta.get('id'), meta.get('sha'), meta.get('size')
    if (not isinstance(ident, str) or not re.fullmatch(r'[0-9a-f]{32}', ident) or
            not isinstance(digest, str) or not re.fullmatch(r'[0-9a-f]{64}', digest) or
            type(size) is not int or size < 0):
        raise ArchiveError('invalid_inventory')
    return ident


def _private_root(root):
    root = Path(root)
    if (not root.is_dir() or root.is_symlink() or root.resolve() != root or
            root.stat().st_uid != os.getuid() or root.stat().st_mode & 0o077):
        raise ArchiveError('private_directory_required')
    return root


def export_copy(folder, output, passphrase):
    folder, output = Path(folder), Path(output)
    _private_root(folder.parent)
    if folder.is_symlink() or not folder.is_dir():
        raise ArchiveError('invalid_copy')
    archive, inventory = folder / 'openclaw.tar.gz', folder / 'inventory.json'
    if any(not p.is_file() or p.is_symlink() for p in (archive, inventory)):
        raise ArchiveError('invalid_copy')
    if inventory.stat().st_size > 1024 * 1024:
        raise ArchiveError('invalid_inventory')
    try:
        meta = json.loads(inventory.read_bytes())
        ident = _validate_metadata(meta)
        if ident != folder.name or archive.stat().st_size != meta['size'] or _hash(archive) != meta['sha']:
            raise ArchiveError('invalid_copy')
        with tempfile.TemporaryDirectory(prefix='.cloud-export-', dir=folder.parent) as tmp:
            package = Path(tmp) / 'payload.tar'
            with tarfile.open(package, 'w', format=tarfile.PAX_FORMAT) as tar:
                tar.add(inventory, arcname='inventory.json', recursive=False)
                tar.add(archive, arcname='openclaw.tar.gz', recursive=False)
            transform(package, output, passphrase)
    except (OSError, ValueError, tarfile.TarError, CryptoError) as exc:
        raise ArchiveError('export_failed') from exc


def import_copy(encrypted, root, passphrase, *, verify_archive):
    """Import into a new local backup directory; existing IDs are never replaced."""
    root = _private_root(root)
    try:
        with tempfile.TemporaryDirectory(prefix='.cloud-import-', dir=root) as tmp:
            tmp = Path(tmp)
            package = tmp / 'payload.tar'
            transform(encrypted, package, passphrase, decrypt=True)
            with tarfile.open(package, 'r:') as tar:
                members = [tar.next() for _ in range(3)]
                if members[2] or not all(members[:2]):
                    raise ArchiveError('invalid_package')
                members = members[:2]
                if (len(members) != 2 or {m.name for m in members} != {'inventory.json', 'openclaw.tar.gz'}
                        or any(not m.isfile() or m.issparse() for m in members)):
                    raise ArchiveError('invalid_package')
                inv = tar.getmember('inventory.json')
                if inv.size > 1024 * 1024:
                    raise ArchiveError('invalid_inventory')
                stream = tar.extractfile(inv)
                if stream is None:
                    raise ArchiveError('invalid_package')
                raw = stream.read(1024 * 1024 + 1)
                meta = json.loads(raw)
                ident = _validate_metadata(meta)
                member = tar.getmember('openclaw.tar.gz')
                if member.size != meta['size']:
                    raise ArchiveError('invalid_package')
                archive = tmp / 'openclaw.tar.gz'
                source = tar.extractfile(member)
                if source is None:
                    raise ArchiveError('invalid_package')
                with archive.open('xb') as target:
                    os.chmod(archive, 0o600)
                    shutil.copyfileobj(source, target, length=1024 * 1024)
                if _hash(archive) != meta['sha']:
                    raise ArchiveError('invalid_package')
                # The checksum alone does not prove this is an OpenClaw backup.
                # Native validation must succeed before making the copy visible.
                if verify_archive(archive, meta) is not True:
                    raise ArchiveError('native_verification_failed')
            # Make both files visible together. RENAME_NOREPLACE even protects empty directories.
            import ctypes
            import errno
            ready = tmp / 'verified'
            ready.mkdir(mode=0o700)
            archive.rename(ready / 'openclaw.tar.gz')
            index = ready / 'inventory.json'
            index.write_bytes(raw)
            index.chmod(0o600)
            libc = ctypes.CDLL(None, use_errno=True)
            if libc.renameat2(-100, os.fsencode(ready), -100, os.fsencode(root / ident), 1):
                if ctypes.get_errno() == errno.EEXIST:
                    raise ArchiveError('copy_exists')
                raise ArchiveError('import_failed')
            return ident
    except CryptoError as exc:
        raise ArchiveError('decrypt_failed') from exc
    except (OSError, ValueError, tarfile.TarError) as exc:
        raise ArchiveError('import_failed') from exc
