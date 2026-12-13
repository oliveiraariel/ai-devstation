"""Offline Microsoft Code adapter tests. All files are confined to a temporary home."""
import hashlib
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from src.editor import provider as editor


class Editor(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        env = patch.dict(os.environ, HOME=tmp.name, PATH="/usr/bin:/bin")
        env.start()
        self.addCleanup(env.stop)
        self.work = self.home / "temp"
        self.work.mkdir()
        self.offer = {"version": "1.2.3", "size": 3,
                      "digest": hashlib.sha256(b"abc").hexdigest()}

    def fixture(self):
        src = self.work / "stage/usr/share/code"
        for directory in ("resources/app", "bin"):
            (src / directory).mkdir(parents=True)
        (src / "resources/app/package.json").write_text(json.dumps({"version": "1.2.3"}))
        (src / "chrome-sandbox").touch()
        (src / "bin/code").write_text("#!/bin/sh\necho 1.2.3\n")
        (src / "bin/code").chmod(0o755)
        (src / "code").write_text(
            "#!/usr/bin/python3\nimport sys\nfrom pathlib import Path\n"
            "with Path(sys.argv[-1]).open('a') as f: f.write('OK')\n")
        (src / "code").chmod(0o755)

    def publish(self):
        with patch.object(editor, "download", lambda url, path, size: path.write_bytes(b"abc")), \
                patch.object(editor, "run"), patch.object(editor, "inspect_local", return_value=None):
            return editor.install(self.work, self.offer, "fixture")

    def test_local_install_and_disposable_file_proof(self):
        self.fixture()
        root = self.publish()
        with patch.object(editor.os, "get_exec_path", return_value=[]):
            local, actual = editor.inspect_local()
        self.assertTrue(local["existing"])
        self.assertEqual(actual, root)
        self.assertEqual(editor.locations()[1].resolve(), root / "bin/code")
        editor.verify(root, "1.2.3", self.work)
        with self.assertRaisesRegex(editor.Stop, "version"):
            editor.verify(root, "1.2.4", self.work)

    def test_corrupt_download_never_extracted(self):
        with patch.object(editor, "download", lambda url, path, size: path.write_bytes(b"bad")), \
                patch.object(editor, "run") as extract, self.assertRaisesRegex(editor.Stop, "integrity"):
            editor.install(self.work, self.offer, "fixture")
        extract.assert_not_called()

    def test_menu_conflict_does_not_replace_personal_files(self):
        self.fixture()
        root, link, menu = editor.locations()
        menu.parent.mkdir(parents=True)
        menu.write_text("existing")
        with self.assertRaisesRegex(editor.Stop, "publish"):
            self.publish()
        self.assertEqual(menu.read_text(), "existing")
        self.assertFalse(root.exists() or link.is_symlink())

    def test_changed_preview_prevents_install(self):
        with patch.object(editor, "inspect_local", return_value=(self.offer, None)), \
                patch.object(editor, "install") as install, patch.object(editor.os,"geteuid",return_value=1000), \
                patch.object(editor.os,"umask"),patch.object(editor.sys, "argv", ["-c","old"]), \
                self.assertRaisesRegex(editor.Stop, "changed"):
            editor.main()
        install.assert_not_called()

    def test_wrong_signer_blocks_before_index(self):
        with patch.object(editor, "download"), patch.object(editor, "run", return_value="untrusted"), \
                self.assertRaisesRegex(editor.Stop, "integrity"):
            editor.metadata(self.work)
