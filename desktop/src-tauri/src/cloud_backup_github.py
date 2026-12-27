"""GitHub Releases transport for encrypted backup bundles.

This is an internal adapter; user confirmation, scheduling, UI and initial
repository provisioning must be supplied by a caller before it can be used.
"""
import base64
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import tempfile

from cloud_backup_archive import export_copy, import_copy, _hash, _private_root
from cloud_backup_policy import assess_destination


class GitHubBackupError(Exception):
    pass


class GitHubCLI:
    def __init__(self, executable='/usr/bin/gh'):
        self.executable = executable

    def run(self, *args):
        env = {k: v for k, v in os.environ.items() if k not in {
            'GH_TOKEN', 'GITHUB_TOKEN', 'GH_ENTERPRISE_TOKEN', 'GITHUB_ENTERPRISE_TOKEN',
            'GH_HOST', 'GH_DEBUG', 'GH_FORCE_TTY', 'CLICOLOR_FORCE'}}
        env.update(PATH='/usr/bin:/bin', GH_NO_UPDATE_NOTIFIER='1',
                   GH_NO_EXTENSION_UPDATE_NOTIFIER='1', GH_PROMPT_DISABLED='1',
                   GH_PAGER='cat', NO_COLOR='1', LC_ALL='C.UTF-8')
        try:
            res = subprocess.run([self.executable, *args], stdin=subprocess.DEVNULL,
                                 stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                 env=env, timeout=1800, check=False)
            if res.returncode or len(res.stdout) > 2 * 1024 * 1024:
                raise GitHubBackupError('github_operation_failed')
            return res.stdout
        except (OSError, subprocess.SubprocessError) as exc:
            raise GitHubBackupError('github_operation_failed') from exc


class Repository:
    def __init__(self, name, repository_id, *, cli=None):
        if (not isinstance(name, str) or not re.fullmatch(
                r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})/[A-Za-z0-9_.-]{1,100}', name)
                or name.split('/')[-1] in ('.', '..')
                or type(repository_id) is not int or repository_id <= 0):
            raise GitHubBackupError('invalid_destination')
        self.name, self.repository_id = name, repository_id
        self.cli = cli or GitHubCLI()

    @classmethod
    def discover(cls, name, *, cli=None):
        """Discover an existing named destination after an explicit user choice."""
        cli = cli or GitHubCLI()
        probe = cls(name, 1, cli=cli)
        try:
            data = json.loads(cli.run('api', '--hostname', 'github.com', f'repos/{probe.name}'))
            repo = cls(probe.name, data['id'], cli=cli)
            repo.check()
            return repo
        except (KeyError, ValueError, TypeError) as exc:
            raise GitHubBackupError('destination_unverified') from exc

    @classmethod
    def create_personal(cls, name, *, cli=None):
        """Create only when explicitly requested; failures may leave a private repo.

        A GitHub 404 is ambiguous. Creation errors are surfaced and never trigger
        taking over an existing repository or changing its visibility.
        """
        if (not isinstance(name, str) or not re.fullmatch(r'[A-Za-z0-9_.-]{1,100}', name)
                or name in ('.', '..')):
            raise GitHubBackupError('invalid_destination')
        cli = cli or GitHubCLI()
        try:
            user = json.loads(cli.run('api', '--hostname', 'github.com', 'user'))
            login = user['login']
            # Validate the name before it can become an API endpoint.
            cls(f'{login}/{name}', 1, cli=cli)
            data = json.loads(cli.run('api', '--hostname', 'github.com', '--method', 'POST',
                'user/repos', '-f', f'name={name}', '-F', 'private=true', '-F', 'auto_init=true'))
            ident = data['id']
            repo = cls(f'{login}/{name}', ident, cli=cli)
            if (data.get('private') is not True or data.get('full_name', '').lower() != repo.name.lower()):
                raise GitHubBackupError('created_destination_unverified')
            current = json.loads(cli.run('api', '--hostname', 'github.com', f'repos/{repo.name}'))
            permissions = current.get('permissions')
            if (current.get('id') != ident or current.get('private') is not True
                    or current.get('archived') is not False or current.get('disabled') is not False
                    or not isinstance(permissions, dict) or permissions.get('push') is not True):
                raise GitHubBackupError('created_destination_unverified')
            marker = json.dumps({'schema': 'devstation-cloud-backup-v1',
                                 'repository_id': ident}, separators=(',', ':')).encode()
            content = base64.b64encode(marker).decode('ascii')
            cli.run('api', '--hostname', 'github.com', '--method', 'PUT',
                    f'repos/{repo.name}/contents/.devstation-backup.json',
                    '-f', 'message=Initialize DevStation backup repository', '-f', f'content={content}')
            repo.check(write=True)
            return repo
        except (KeyError, ValueError, TypeError) as exc:
            raise GitHubBackupError('created_destination_unverified') from exc

    def check(self, *, write=False):
        try:
            repo = json.loads(self.cli.run('api', '--hostname', 'github.com',
                                           f'repos/{self.name}'))
            obj = json.loads(self.cli.run('api', '--hostname', 'github.com',
                f'repos/{self.name}/contents/.devstation-backup.json'))
            if obj.get('encoding') != 'base64' or obj.get('type') != 'file':
                raise GitHubBackupError('marker_unverified')
            marker = json.loads(base64.b64decode(obj['content'], validate=False))
        except (KeyError, ValueError, TypeError) as exc:
            raise GitHubBackupError('destination_unverified') from exc
        reason = assess_destination(repo, marker, self.repository_id, write=write)
        if reason != 'ready':
            raise GitHubBackupError(reason)

    def _download(self, tag, directory):
        self.cli.run('release', 'download', tag, '--repo', self.name,
                     '--pattern', 'backup.gpg', '--dir', str(directory))
        result = Path(directory) / 'backup.gpg'
        if not result.is_file() or result.is_symlink():
            raise GitHubBackupError('download_failed')
        return result

    def list_backups(self):
        """List at most 100 published backup releases; older copies are not deleted."""
        self.check()
        try:
            rows = json.loads(self.cli.run('release', 'list', '--repo', self.name,
                '--exclude-drafts', '--limit', '100', '--json', 'tagName,createdAt,isDraft'))
            if not isinstance(rows, list):
                raise ValueError('not a list')
            return [{'tag': item['tagName'], 'created': item['createdAt']} for item in rows
                    if isinstance(item, dict) and item.get('isDraft') is False
                    and isinstance(item.get('tagName'), str)
                    and re.fullmatch(r'devstation-backup-[0-9a-f]{32}', item['tagName'])
                    and isinstance(item.get('createdAt'), str)]
        except (KeyError, ValueError, TypeError) as exc:
            raise GitHubBackupError('list_failed') from exc

    def upload(self, local_folder, scratch_root, passphrase):
        """Encrypt locally, upload a draft, download it back, then publish it."""
        root = _private_root(scratch_root)
        self.check(write=True)
        tag = 'devstation-backup-' + secrets.token_hex(16)
        with tempfile.TemporaryDirectory(prefix='.cloud-upload-', dir=root) as tmp:
            tmp = Path(tmp)
            encrypted = tmp / 'backup.gpg'
            export_copy(local_folder, encrypted, passphrase)
            expected = _hash(encrypted)
            self.check(write=True)
            self.cli.run('release', 'create', tag, str(encrypted), '--repo', self.name,
                         '--draft', '--title', tag, '--notes', 'Encrypted DevStation backup')
            downloaded = tmp / 'download'
            downloaded.mkdir(mode=0o700)
            self.check()
            received = self._download(tag, downloaded)
            if _hash(received) != expected:
                raise GitHubBackupError('remote_mismatch')
            self.check(write=True)
            self.cli.run('release', 'edit', tag, '--repo', self.name, '--draft=false')
        return tag

    def download(self, tag, local_root, passphrase, *, verify_archive):
        if not isinstance(tag, str) or not re.fullmatch(r'devstation-backup-[0-9a-f]{32}', tag):
            raise GitHubBackupError('invalid_backup')
        root = _private_root(local_root)
        self.check()
        with tempfile.TemporaryDirectory(prefix='.cloud-download-', dir=root) as tmp:
            encrypted = self._download(tag, tmp)
            return import_copy(encrypted, root, passphrase, verify_archive=verify_archive)
