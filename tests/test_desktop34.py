"""Oracle Desktop and HR. No system changes or real database required."""
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from test_batch import module


class OracleStudy(unittest.TestCase):
    def setUp(self):
        a=self.a=module('desktop/src-tauri/src/install.py')
        tmp=tempfile.TemporaryDirectory(prefix='Study test ')
        self.addCleanup(tmp.cleanup)
        a.HOME=Path(tmp.name)
        a.DATA=a.HOME/'.local/share/ai-devstation'
        a.DATA.mkdir(parents=True)
        a.JDK17=a.HOME/'jdk'
        (a.JDK17/'bin').mkdir(parents=True)
        (a.JDK17/'bin/java').touch()
        a.BSDTAR=a.HOME/'bsdtar'
        a.BSDTAR.touch()

    def test_standalone_install_repeat_and_archive(self):
        a=self.a
        def unpack(*args,cwd):
            root=cwd/'opt/sqldeveloper'
            (root/'sqldeveloper/bin').mkdir(parents=True)
            (root/'sqldeveloper.sh').write_text('#!/bin/sh')
        with patch.object(a,'fetch_rpm') as fetch,patch.object(a,'run',side_effect=unpack):
            self.assertEqual(a.execute(a.DESKTOP,None),'done')
            self.assertTrue(a.desktop_ready())
            self.assertEqual(a.preview([a.DESKTOP])['rows'][0]['state'],'present')
            self.assertEqual(a.install_desktop(),'present')
            fetch.assert_called_once()
        root,menu=a.paths(a.DESKTOP)
        self.assertIn(str(root/'devstation-launch'),menu.read_text())
        self.assertIn('JAVA_HOME',(root/'devstation-launch').read_text())
        row=a.inspect_removal(a.DESKTOP,a.receipt(a.DESKTOP),False)
        self.assertEqual(a.remove_one(row),'archived')
        self.assertFalse(menu.exists())
        self.assertFalse(root.exists())

    def test_changed_download_rejected(self):
        a=self.a
        response=io.BytesIO(b'not oracle')
        response.geturl=lambda:a.RPM
        with patch.object(a.urllib.request,'urlopen',return_value=response),patch.object(a,'run') as run:
            with self.assertRaisesRegex(a.Stop,'integrity'):
                a.install_desktop()
            run.assert_not_called()

    def test_preserve_existing(self):
        a=self.a
        root,menu=a.paths(a.DESKTOP)
        root.mkdir()
        with self.assertRaisesRegex(a.Stop,'conflict'):
            a.install_desktop()
        self.assertTrue(root.exists())

    def test_hr_recheck(self):
        a=self.a
        (a.DATA/'oracle-hr.txt').touch()
        info=json.dumps([dict(Config=dict(Labels={'io.devstation.study':'1'}),State=dict(Running=True))])
        with patch.object(a,'run',return_value=info),patch.object(a,'sql',return_value='HR_READY'),patch.object(a,'scan_cmd',side_effect=lambda *args: info if args[0]==a.POD else ''):
            self.assertEqual([r['state'] for r in a.preview([a.DBFREE,a.HR])['rows']],['present','present'])
            self.assertEqual(next(r for r in a.scan_catalog() if r['id']==a.HR)['presence'],'Present')
        with patch.object(a,'running_oracle',return_value=False),patch.object(a,'sql') as sql:
            self.assertEqual(a.preview([a.DBFREE,a.HR])['rows'][1]['state'],'pending')
            sql.assert_not_called()
