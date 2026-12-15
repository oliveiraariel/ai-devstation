import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from test_batch import module


class StudyAccess(unittest.TestCase):
    def setUp(self):
        self.a=a=module('desktop/src-tauri/src/hr_connect.py')
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        a.HOME=Path(temp.name)
        a.DATA=a.HOME/'data'
        a.DATA.mkdir()
        self.file=a.HOME/'.sqldeveloper'/a.PROFILE/'o.jdeveloper.db.connection/connections.json'
        self.creds=a.DATA/'oracle-hr.txt'
        self.creds.write_text(a.ENDPOINT+'\nHR\nHr9LocalTest\n')
        self.creds.chmod(0o600)

    def test_merge_once_backup_no_secret(self):
        a=self.a
        self.file.parent.mkdir(parents=True)
        old='{"connections":[{"name":"Faculdade"}],"other":1}'
        self.file.write_text(old)
        self.assertEqual(a.prepare(),'ready')
        self.assertEqual(a.prepare(),'ready')
        self.assertEqual(next(a.DATA.glob('*.bak')).read_text(),old)
        self.assertEqual(json.loads(self.file.read_text())['connections'],[{'name':'Faculdade'},a.ENTRY])
        for p in (self.file,a.DATA/'HR-DevStation.json'):
            self.assertNotIn('Hr9LocalTest',p.read_text())
            self.assertEqual(p.stat().st_mode&0o777,0o600)

    def test_foreign_profile_and_malformed_file(self):
        a=self.a
        self.file.parent.mkdir(parents=True)
        self.file.write_text('bad')
        self.assertEqual(a.prepare(),'import')
        self.assertEqual(self.file.read_text(),'bad')
        self.file.write_text(json.dumps({'connections':[{'name':a.LABEL}]}))
        with self.assertRaisesRegex(a.Issue,'conflict'):
            a.prepare()

    def test_no_link_writes(self):
        self.file.parent.mkdir(parents=True)
        self.file.symlink_to(self.creds)
        self.assertEqual(self.a.prepare(),'import')
        self.assertEqual(self.a.password(),'Hr9LocalTest')

    def test_stopped_and_login_and_tables(self):
        a=self.a
        a.POD='/usr/bin/python3'
        info=json.dumps([dict(Id='a'*64, Config=dict(Labels={'io.devstation.study':'1'}), State=dict(Running=False))])
        for result,reason in [('','login'),('LOGIN_OK','tables'),('LOGIN_OK TABLES_OK',None)]:
            with patch.object(a,'pod',side_effect=[info,'started','127.0.0.1:1521','ACCOUNT_OPEN PDB_READY',result]) as run:
                if reason:
                    with self.assertRaisesRegex(a.Issue,reason):
                        a.check()
                else:
                    a.check()
                self.assertEqual(run.call_args_list[1].args[0],'start')
                self.assertNotIn('Hr9LocalTest',str(run.call_args.args))
                self.assertIn('Hr9LocalTest',run.call_args.kwargs['data'])

    def test_credential_permissions(self):
        self.creds.chmod(0o644)
        with self.assertRaisesRegex(self.a.Issue,'credentials'):
            self.a.password()

    def test_shortcut_optout_preservation_and_cleanup(self):
        a=module('desktop/src-tauri/src/install.py')
        exec(Path('desktop/src-tauri/src/shortcuts.py').read_text(),vars(a))
        desk=self.a.HOME
        req=dict(revision='review',shortcuts=False)
        result=dict(rows=[dict(id='git',state='done'),dict(id='venv',state='done'),dict(id='python3',state='failed')])
        with patch.object(a,'desktop_dir',return_value=desk):
            a.desktop_results(req,result)
            self.assertFalse(list(desk.glob('*.desktop')))
            req['shortcuts']=True
            a.desktop_results(req,result)
            link,=desk.glob('*.desktop')
            self.assertTrue(os.access(link,os.X_OK))
            if shutil.which('desktop-file-validate'):
                subprocess.run(['desktop-file-validate',link],check=True)
            a.desktop_results(req,result)
            self.assertEqual(result['shortcutsCreated'],0)
            original=link.read_bytes()
            link.write_bytes(b'custom')
            result['rows'][0]['state']='removed'
            req.update(remove=True,shortcuts=False)
            a.desktop_results(req,result)
            self.assertEqual(link.read_bytes(),b'custom')
            link.write_bytes(original)
            a.desktop_results(req,result)
            self.assertFalse(link.exists())
