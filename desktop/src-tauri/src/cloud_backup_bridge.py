"""OpenClaw adapter for cloud operations; loaded beside the local adapter.

Requests arrive over the provider's standard-input pipe. Passwords are not
passed in argv or included in responses. The UI must obtain consent for writes.
"""
from cloud_backup_service import CloudBackupService
from cloud_backup_github import GitHubBackupError
from cloud_backup_archive import ArchiveError
from cloud_backup_crypto import CryptoError


def cloud_service():
    def verify_native(archive, metadata):
        result = backup_check(archive)
        version = metadata.get('version')
        return isinstance(version, str) and bool(version) and result.get('runtimeVersion') == version

    return CloudBackupService(backup_root(), backup_verify, verify_native)


def cloud_action(request):
    if os.geteuid() == 0 or not isinstance(request, dict):
        raise Stop('cloud_failed')
    op = request.get('op')
    if op not in ('discover', 'create', 'list', 'upload', 'download'):
        raise Stop('selection')
    name = request.get('repository', '')
    ident = request.get('repoId')
    backup = request.get('backupId', '')
    tag = request.get('tag', '')
    password = request.get('password', '')
    if (not isinstance(name, str) or len(name) > 140 or
            not isinstance(backup, str) or len(backup) > 32 or
            not isinstance(tag, str) or len(tag) > 80 or
            not isinstance(password, str) or len(password) > 1024 or
            (op in ('list', 'upload', 'download') and (type(ident) is not int or ident <= 0)) or
            (op == 'upload' and (not re.fullmatch('[a-f0-9]{32}', backup) or len(password) < 12)) or
            (op == 'download' and not password)):
        raise Stop('selection')
    try:
        DATA.mkdir(mode=0o700, parents=True, exist_ok=True)
        with (DATA/'batch.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            service = cloud_service()
            if op == 'create':
                return service.create(name)
            if op == 'discover':
                return service.discover(name)
            if op == 'list':
                return {'rows': service.list_backups(name, ident)}
            if op == 'upload':
                return {'tag': service.upload(name, ident, backup, password)}
            return {'id': service.download(name, ident, tag, password)}
    except (GitHubBackupError, ArchiveError, CryptoError, OSError, ValueError) as exc:
        reason = str(exc)
        if reason == 'copy_exists':
            raise Stop('cloud_copy_exists') from exc
        if reason in ('not_private', 'identity_changed', 'marker_unverified',
                      'read_not_confirmed', 'write_not_confirmed', 'unavailable'):
            raise Stop('cloud_destination') from exc
        raise Stop('cloud_failed') from exc
