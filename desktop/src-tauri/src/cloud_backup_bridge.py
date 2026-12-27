"""OpenClaw adapter for cloud operations; loaded beside the local adapter.

This bridge has no desktop command registered yet. The caller must protect
secrets, serialize with local backup/restore and obtain consent for mutations.
"""
from cloud_backup_service import CloudBackupService


def cloud_service():
    def verify_native(archive, metadata):
        result = backup_check(archive)
        version = metadata.get('version')
        return isinstance(version, str) and bool(version) and result.get('runtimeVersion') == version

    return CloudBackupService(backup_root(), backup_verify, verify_native)
