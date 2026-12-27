"""Coordinates local verification and the GitHub transport.

Not yet registered as a desktop command. Callers must collect explicit consent
for creation, uploads and imports and must keep the recovery password secret.
"""
from cloud_backup_github import Repository


class CloudBackupService:
    def __init__(self, local_root, verify_local, verify_native, *, cli=None):
        self.local_root = local_root
        self.verify_local = verify_local
        self.verify_native = verify_native
        self.cli = cli

    def create(self, name):
        repo = Repository.create_personal(name, cli=self.cli)
        return {'repository': repo.name, 'id': repo.repository_id}

    def discover(self, name):
        repo = Repository.discover(name, cli=self.cli)
        return {'repository': repo.name, 'id': repo.repository_id}

    def list_backups(self, name, repo_id):
        return Repository(name, repo_id, cli=self.cli).list_backups()

    def upload(self, name, repo_id, backup_id, password):
        # backup_verify checks both the manifest hash and native OpenClaw format.
        meta, archive = self.verify_local(backup_id)
        if meta.get('id') != backup_id or archive.name != 'openclaw.tar.gz':
            raise ValueError('invalid_local_copy')
        return Repository(name, repo_id, cli=self.cli).upload(
            archive.parent, self.local_root, password)

    def download(self, name, repo_id, tag, password):
        # The callback must check the native OpenClaw format before publication.
        return Repository(name, repo_id, cli=self.cli).download(
            tag, self.local_root, password, verify_archive=self.verify_native)
