"""Offline checks for full Oracle provisioning and SQL Developer."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from test_batch import module

SRC = Path('desktop/src-tauri/src')
TOKEN = '123456789abc'


class StudySetup(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.a = a = module(SRC/'install.py')
        a.HOME = a.DATA = Path(temp.name)
        a.HR_BUNDLE = {p.stem: p.read_text() for p in (SRC/'hr').glob('*.sql')}

    def test_install_and_connect_complete(self):
        a = self.a
        edition='full'
        record = dict(Config=dict(Labels={'io.devstation.study':'1',
            'io.devstation.storage':TOKEN,'io.devstation.edition':edition}),
            State=dict(Running=True),Mounts=[dict(Name='devstation-data-'+TOKEN,
            Destination='/opt/oracle/oradata')])
        replies = [json.dumps([record]), 'DS_READY', '', '127.0.0.1:1521',
            'Service "freepdb1" has 1 instance(s).\n Instance "FREE", status READY',
            'User created.',
            'LOGIN_OK','success','HR_READY','HR_OK']
        with patch.object(a.subprocess,'run',side_effect=[
                Mock(stdout=x,stderr='',returncode=0) for x in replies]) as runner:
            self.assertEqual(a.oracle(a.HR),'done')
            calls = runner.call_args_list
            self.assertIn('default tablespace USERS quota 100M on USERS',calls[5].kwargs['input'])
            self.assertIn('grant create session',calls[5].kwargs['input'])
            self.assertIn('CREATE TABLE employees',calls[7].kwargs['input'])
            self.assertIn('INSERT INTO employees',calls[7].kwargs['input'])
            self.assertIn('count(*)=107',calls[9].kwargs['input'])
            self.assertFalse((a.DATA/'hr-grant.pending').exists())
            self.assertFalse(any('pull' in c.args[0] for c in calls))

    def test_jdk17_requires_compiler_and_runtime(self):
        a = self.a
        for compiler,expected in [('javac 17.0.13','verified'),('javac 21','pending'),(None,'pending')]:
            with patch.object(a,'run',side_effect=['openjdk 17.0.13',compiler]) as run:
                self.assertEqual(a.postcheck('OpenJDK 17'),expected)
                self.assertEqual([c.args[1] for c in run.call_args_list],['--version']*2)

    def test_shortcut_reopens_profile_after_database_restart(self):
        helper = module(SRC/'hr_connect.py')
        helper.HOME = self.a.HOME
        helper.DATA = self.a.DATA
        helper.POD = '/usr/bin/python3'
        root = helper.DATA/'sqldeveloper'
        root.mkdir()
        launcher = root/'sqldeveloper.sh'
        launcher.touch(mode=0o700)
        credentials = helper.DATA/'oracle-hr.txt'
        credentials.write_text(helper.ENDPOINT+'\nHR\nhr\n')
        credentials.chmod(0o600)
        config = helper.HOME/'.sqldeveloper'/helper.PROFILE/'o.jdeveloper.db.connection/connections.json'
        for running in (True,False):
            info = dict(Id='a'*64, Config=dict(Labels={'io.devstation.study':'1',
                        'io.devstation.edition':'full'}), State=dict(Running=running))
            responses = [json.dumps([info])] + ([] if running else ['started']) + [
                '127.0.0.1:1521','ACCOUNT_OPEN PDB_READY','LOGIN_OK TABLES_OK']
            with patch.object(helper,'pod',side_effect=responses), patch.object(
                    helper,'running',return_value=False), patch.object(helper.subprocess,'Popen') as launch:
                self.assertEqual(helper.launch(),'ready')
                launch.assert_called_once()
            self.assertEqual(json.loads(config.read_text())['connections'],[helper.ENTRY])
