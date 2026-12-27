"""End-to-end release transport with synthetic data and a fake GitHub CLI."""
import base64
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'desktop/src-tauri/src'))
import cloud_backup_github as cloud


class FakeCLI:
    def __init__(self):
        self.repo = {'id': 42, 'private': True, 'archived': False, 'disabled': False,
                     'permissions': {'pull': True, 'push': True}}
        self.marker = {'schema': 'devstation-cloud-backup-v1', 'repository_id': 42}
        self.assets = {}
        self.published = []
        self.corrupt_download = False
        self.calls = []

    def run(self, *args):
        self.calls.append(args)
        if args[0] == 'api':
            if '/releases/tags/' in args[-1]:
                tag = args[-1].split('/')[-1]
                return json.dumps(dict(id=int(tag[-1]), name=tag, tag_name=tag,
                    draft=tag not in self.published, assets=[dict(name='backup.gpg')])).encode()
            if 'DELETE' in args:
                return b''
            if 'user/repos' in args:
                return json.dumps({'id': 42, 'private': True,
                                   'full_name': 'person/backup'}).encode()
            if args[-1] == 'user':
                return b'{"login":"person"}'
            if 'PUT' in args:
                return b'{}'
            if args[-1].endswith('.devstation-backup.json'):
                return json.dumps({'type': 'file', 'encoding': 'base64',
                    'content': base64.b64encode(json.dumps(self.marker).encode()).decode()}).encode()
            return json.dumps(self.repo).encode()
        if args[:2] == ('release', 'create'):
            self.assets[args[2]] = Path(args[3]).read_bytes()
            return b''
        if args[:2] == ('release', 'download'):
            data = self.assets[args[2]]
            if self.corrupt_download:
                data += b'corruption'
            (Path(args[args.index('--dir') + 1]) / 'backup.gpg').write_bytes(data)
            return b''
        if args[:2] == ('release', 'edit'):
            self.published.append(args[2])
            return b''
        if args[:2] == ('release', 'list'):
            return json.dumps([{'tagName': tag, 'createdAt': '2026-12-26T00:00:00Z',
                                'isDraft': False} for tag in self.published] + [
                {'tagName': 'unrelated', 'createdAt': '2026-12-26T00:00:00Z', 'isDraft': False},
                {'tagName': 'devstation-backup-' + 'b' * 32, 'createdAt': '2026-12-26T00:00:00Z',
                 'isDraft': True}]).encode()
        raise AssertionError(args)


@unittest.skipUnless(Path('/usr/bin/gpg').is_file(), 'GnuPG unavailable')
class GitHubTransport(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.src = self.root / 'source'
        self.dst = self.root / 'destination'
        self.src.mkdir(mode=0o700)
        self.dst.mkdir(mode=0o700)
        ident = 'a' * 32
        self.folder = self.src / ident
        self.folder.mkdir(mode=0o700)
        data = b'private synthetic payload'
        (self.folder / 'openclaw.tar.gz').write_bytes(data)
        (self.folder / 'inventory.json').write_text(json.dumps({
            'id': ident, 'sha': hashlib.sha256(data).hexdigest(), 'size': len(data)}))
        self.cli = FakeCLI()
        self.repo = cloud.Repository('person/backup', 42, cli=self.cli)

    def test_encrypt_upload_verify_and_download(self):
        tag = self.repo.upload(self.folder, self.src, 'example password')
        self.assertEqual(self.cli.published, [tag])
        self.assertEqual([x['tag'] for x in self.repo.list_backups()], [tag])
        self.assertNotIn(b'private synthetic payload', self.cli.assets[tag])
        ident = self.repo.download(tag, self.dst, 'example password',
                                   verify_archive=lambda path, meta: True)
        self.assertEqual((self.dst / ident / 'openclaw.tar.gz').read_bytes(),
                         b'private synthetic payload')

    def history(self):
        history = []
        for i in range(1, 6):
            tag = 'devstation-backup-' + str(i)*32
            data = tag.encode()
            self.cli.assets[tag] = data
            self.cli.published.append(tag)
            if i != 1:  # Manual release, never owned by the schedule.
                history.append(dict(tag=tag, digest=hashlib.sha256(data).hexdigest()))
        return history

    def test_retention_checks_newest_and_excludes_manual_backups(self):
        history = self.history()
        self.repo.prune(history, 0, self.src)
        self.assertEqual(self.cli.calls, [])
        self.repo.prune(history, 3, self.src)
        self.assertEqual(len(history), 3)
        self.assertEqual([args[-1] for args in self.cli.calls if 'DELETE' in args],
                         ['repos/person/backup/releases/2'])

    def test_no_removal_on_corruption_or_unpublished_backup(self):
        history = self.history()
        for index in (-1, 0):
            tag = history[index]['tag']
            self.cli.assets[tag] += b'changed'
            with self.assertRaisesRegex(cloud.GitHubBackupError, 'remote_mismatch'):
                self.repo.prune(history, 3, self.src)
            self.cli.assets[tag] = tag.encode()
        self.cli.published.pop()
        with self.assertRaisesRegex(cloud.GitHubBackupError, 'invalid_backup'):
            self.repo.prune(history, 3, self.src)
        self.assertEqual(len(history), 4)
        self.assertFalse(any('DELETE' in args for args in self.cli.calls))

    def test_interrupted_upload_never_publishes_and_removes_staging(self):
        run = self.cli.run
        def interrupted(*args):
            if args[:2] == ('release', 'download'):
                raise cloud.GitHubBackupError('github_operation_failed')
            return run(*args)
        self.cli.run = interrupted
        with self.assertRaisesRegex(cloud.GitHubBackupError, 'github_operation_failed'):
            self.repo.upload(self.folder, self.src, 'synthetic-example')
        self.assertEqual(self.cli.published, [])
        self.assertEqual(list(self.src.iterdir()), [self.folder])
        self.assertEqual(len(self.cli.assets), 1)

    def test_public_repo_blocks_any_write(self):
        self.cli.repo['private'] = False
        with self.assertRaisesRegex(cloud.GitHubBackupError, 'not_private'):
            self.repo.upload(self.folder, self.src, 'example password')
        self.assertEqual(self.cli.assets, {})

    def test_remote_mismatch_keeps_draft_unpublished(self):
        self.cli.corrupt_download = True
        with self.assertRaisesRegex(cloud.GitHubBackupError, 'remote_mismatch'):
            self.repo.upload(self.folder, self.src, 'example password')
        self.assertEqual(self.cli.published, [])
        self.assertEqual(len(self.cli.assets), 1)

    def test_wrong_id_and_bad_marker_prevent_access(self):
        self.cli.repo['id'] = 43
        with self.assertRaisesRegex(cloud.GitHubBackupError, 'identity_changed'):
            self.repo.check()

    def test_discovery_checks_marker_before_accepting_a_repository(self):
        found = cloud.Repository.discover('person/backup', cli=self.cli)
        self.assertEqual(found.repository_id, 42)
        self.cli.marker['repository_id'] = 43
        with self.assertRaisesRegex(cloud.GitHubBackupError, 'marker_unverified'):
            cloud.Repository.discover('person/backup', cli=self.cli)
        self.cli.repo['id'] = 42
        self.cli.marker['repository_id'] = 43
        with self.assertRaisesRegex(cloud.GitHubBackupError, 'marker_unverified'):
            self.repo.check()

    def test_untrusted_destination_and_tag_are_rejected(self):
        for name in ('person/..', '../backup', 'person/backup/other', 'person/backup;whoami'):
            with self.assertRaises(cloud.GitHubBackupError):
                cloud.Repository(name, 42, cli=self.cli)
        with self.assertRaisesRegex(cloud.GitHubBackupError, 'invalid_backup'):
            self.repo.download('../../other', self.dst, 'password', verify_archive=lambda *_: True)

    def test_create_personal_requests_private_repo_and_marker(self):
        repo = cloud.Repository.create_personal('backup', cli=self.cli)
        self.assertEqual((repo.name, repo.repository_id), ('person/backup', 42))
        create = next(args for args in self.cli.calls if 'user/repos' in args)
        self.assertIn('private=true', create)
        self.assertIn('auto_init=true', create)
        self.assertTrue(any('PUT' in args for args in self.cli.calls))

    def test_created_repo_must_remain_private_before_marker(self):
        self.cli.repo['private'] = False
        with self.assertRaisesRegex(cloud.GitHubBackupError, 'created_destination_unverified'):
            cloud.Repository.create_personal('backup', cli=self.cli)
        self.assertFalse(any('PUT' in args for args in self.cli.calls))


if __name__ == '__main__':
    unittest.main()
