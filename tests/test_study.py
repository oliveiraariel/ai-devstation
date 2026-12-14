"""Run the real isolated Python labs. Never touch the user's actual home."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import sqlite3
import subprocess
import unittest


@unittest.skipIf(os.geteuid() == 0, "the desktop only runs unprivileged")
class Study(unittest.TestCase):
    def test_repeat_preserves_existing_work_and_validates_examples(self):
        with TemporaryDirectory(prefix="Aulas de lógica ") as temp:
            env = dict(os.environ, HOME=temp)
            script = Path("desktop/src-tauri/src/study.py").read_text()
            def create():
                name = subprocess.check_output(
                    ["/usr/bin/python3", "-I", "-B", "-c", script], env=env, text=True
                ).strip()
                self.assertRegex(name, r"^DevStation-Estudos-[A-Za-z0-9_-]+$")
                return Path(temp) / name
            first = create()
            (first / "consulta.sql").write_text("SELECT 42")
            second = create()
            self.assertNotEqual(first, second)
            self.assertEqual((first / "consulta.sql").read_text(), "SELECT 42")
            self.assertTrue((second / ".venv/bin/python").is_file())
            db = sqlite3.connect(second / "aulas.db")
            try:
                result = db.execute((second / "consulta.sql").read_text()).fetchall()
                self.assertEqual(len(result), 3)
                self.assertEqual(result[0], ("Caio", "SQL", 9))
            finally:
                db.close()
