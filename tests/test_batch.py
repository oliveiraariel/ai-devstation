"""Offline tests for the native selection executor. No package manager writes."""
import io
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

def module(path):
    spec = importlib.util.spec_from_file_location("adapter", path)
    adapter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(adapter)
    return adapter


class Batch(unittest.TestCase):
    def setUp(self):
        self.a = module("desktop/src-tauri/src/install.py")
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.a.HOME = Path(temp.name)
        self.a.DATA = Path(temp.name) / "private"
        self.a.BIN = Path(temp.name) / "bin"

    def test_mapping(self):
        planned = {name for g in json.loads(Path("src/catalog/planning.json").read_text()) for name in g["names"]}
        core = set("git gh code python3 venv node npm openclaw gateway adaptive skills bridge control-room".split())
        self.assertEqual(set(self.a.ROUTES), core | planned)
        self.assertEqual(len(self.a.ROUTES),145)
        self.assertTrue(all(s.startswith("https://") for s in self.a.GUIDE.values()))

    def test_reject_unknown_or_duplicate(self):
        for values in [[], ["missing"], ["git","git"]]:
            with self.assertRaises(self.a.Stop):
                self.a.preview(values)

    def test_history_is_local_and_failed_operations_do_not_pass(self):
        a = self.a
        plan = a.preview(["Express","React","gateway"])
        events = []
        with patch.object(a,"execute",side_effect=[a.Stop("command"),"done"]),patch.object(a,"receipt",return_value={"route":"npm"}):
            result = a.apply(plan,lambda row:events.append(row.copy()),False,{})
        self.assertEqual([r["state"] for r in result["rows"]],["failed","done","guide"])
        self.assertEqual([r["passed"] for r in a.history()],[1,0])
        self.assertEqual(events[0]["state"],"running")
        self.assertNotIn(str(a.HOME),json.dumps(a.history()))

    def test_dependent_items_do_not_run_on_failure(self):
        a=self.a
        plan=a.preview(["Vue","Nuxt"])
        with patch.object(a,"execute",side_effect=a.Stop("command")) as execute:
            rows=a.apply(plan,lambda _:None,False,{"Nuxt":["Vue"]})["rows"]
        self.assertEqual(execute.call_count,1)
        self.assertEqual(rows[1]["reason"],"dependency")

    def test_no_upgrades_or_removal(self):
        for txt in ["Remv git","Inst git [1] (2 repo)",""]:
            with patch.object(self.a,"run",return_value=txt):
                self.assertIsNone(self.a.apt_plan(["git"]))

    def test_package_plan_one_authorization_and_confirmation(self):
        a=self.a
        with patch.object(a,"run",return_value="Inst git (1.2 example)\nInst curl (2.0 example)"):
            changes=a.apt_plan(["git","curl"])
        with patch.object(a,"installed",return_value={"git":"1.2","curl":"2.0"}),patch.object(a,"apt_plan",return_value=changes),patch.object(a,"apt_request") as run:
            rows=[{"id":x,"state":"pending","route":"APT"} for x in ["git","curl"]]
            plan=dict(rows=rows,packages=["git","curl"],changes=changes)
            a.apply(plan,lambda _:None,False,{})
            self.assertEqual(run.call_count,1)
            self.assertEqual(run.call_args.args[0],dict(pins=changes,changes=changes))
            self.assertTrue(all(r["state"]=="done" for r in rows))

    def test_apt_drift(self):
        a=self.a
        with patch.object(a,"apt_plan",return_value=["git=2"]),patch.object(a,"run") as run:
            rows=[{"id":"git","state":"pending","route":"APT"}]
            a.apply(dict(rows=rows,packages=["git"],changes=["git=1"]),lambda _:None,False,{})
            run.assert_not_called()
            self.assertEqual(rows[0]["reason"],"changed")

    def test_oracle_conflict(self):
        a=self.a
        with patch.object(a,"run",return_value='[{"Config":{"Labels":{}}}]') as run:
            with self.assertRaisesRegex(a.Stop,"conflict"):
                a.oracle("Oracle AI Database Free")
            self.assertEqual(run.call_count,1)

    def test_existing_hr_is_not_replaced(self):
        a=self.a
        with patch.object(a,"run",return_value='[{"Config":{"Labels":{"io.devstation.study":"1","io.devstation.storage":"123456789abc"}},"Mounts":[{"Name":"devstation-data-123456789abc","Destination":"/opt/oracle/oradata"}],"State":{"Running":true}}]'),patch.object(a,"sql",side_effect=["DS_READY","HR_FOUND","HR_OK","HR_READY"]),patch.object(a,"read_url") as fetch:
            self.assertEqual(a.oracle("Oracle HR"),"present")
            fetch.assert_not_called()

    def test_oracle_hash_failure_does_not_create_credentials(self):
        a=self.a
        with patch.object(a,"run",return_value='[{"Config":{"Labels":{"io.devstation.study":"1","io.devstation.storage":"123456789abc"}},"Mounts":[{"Name":"devstation-data-123456789abc","Destination":"/opt/oracle/oradata"}],"State":{"Running":true}}]'),patch.object(a,"sql",side_effect=["DS_READY",""]),patch.object(a,"read_url",return_value=b"changed"):
            with self.assertRaisesRegex(a.Stop,"integrity"):
                a.oracle("Oracle HR")
            self.assertFalse((a.DATA/"oracle-hr.txt").exists())

    def test_guide_outside_allowlist(self):
        with patch("sys.stdin", io.StringIO(json.dumps({"guide":"unlisted"}))),patch.object(self.a.subprocess,"Popen") as spawn:
            with self.assertRaises(KeyError):
                self.a.main()
            spawn.assert_not_called()

class OracleEdition(unittest.TestCase):
    def test_new_database_image(self):
        app = module("desktop/src-tauri/src/install.py")
        with tempfile.TemporaryDirectory() as home:
            app.HOME = app.DATA = Path(home)
            for lite, tag in [(False, "latest"), (True, "23.26.3.0-lite-amd64")]:
                with self.subTest(lite=lite), patch.object(app.shutil, "disk_usage") as disk, patch.object(app, "report"), patch.object(app, "run", side_effect=[None, RuntimeError("pull")]) as run:
                    disk.return_value.free = 20 * 1024**3
                    with self.assertRaisesRegex(RuntimeError, "pull"):
                        app.oracle(app.DBFREE, lite)
                    self.assertEqual(run.call_args.args[1:], ("pull", "container-registry.oracle.com/database/free:" + tag))
