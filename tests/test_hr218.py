"""Offline tests for HR provisioning, including interrupted permission grants."""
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

    def test_install_and_connect_both_editions(self):
        a = self.a
        for edition, space in [('lite','DATA'), ('full','USERS')]:
            with self.subTest(edition=edition):
                record = dict(Config=dict(Labels={'io.devstation.study':'1',
                    'io.devstation.storage':TOKEN,'io.devstation.edition':edition}),
                    State=dict(Running=True),Mounts=[dict(Name='devstation-data-'+TOKEN,
                    Destination='/opt/oracle/oradata')])
                replies = [json.dumps([record]), 'DS_READY', '', '127.0.0.1:1521',
                    'Service "freepdb1" has 1 instance(s).\n Instance "FREE", status READY',
                    'DS_TS='+space,'User created.', '113', 'Grant succeeded.',
                    'LOGIN_OK','success','HR_READY','HR_OK']
                with patch.object(a.subprocess,'run',side_effect=[
                        Mock(stdout=x,stderr='',returncode=0) for x in replies]) as runner:
                    self.assertEqual(a.oracle(a.HR,lite=edition=='lite'),'done')
                    calls = runner.call_args_list
                    self.assertIn('quota 100M on "'+space+'"',calls[6].kwargs['input'])
                    self.assertIn('grant create session',calls[8].kwargs['input'])
                    self.assertIn('CREATE TABLE employees',calls[10].kwargs['input'])
                    self.assertIn('INSERT INTO employees',calls[10].kwargs['input'])
                    self.assertIn('count(*)=107',calls[12].kwargs['input'])
                    self.assertFalse((a.DATA/'hr-grant.pending').exists())
                    self.assertFalse(any('pull' in c.args[0] for c in calls))

    def test_grant_retry_only_for_same_volume_and_user(self):
        a = self.a
        with patch.object(a,'sql',side_effect=['DS_TS=USERS','','99',a.Stop('hr_grant:ORA-01031')]):
            with self.assertRaisesRegex(a.Stop,'hr_grant:ORA-01031'):
                a.provision_hr(TOKEN,False)
        for token,uid in [('abcdef123456','99'),(TOKEN,'100')]:
            with patch.object(a,'sql',return_value=uid) as sql, self.assertRaisesRegex(a.Stop,'hr_partial'):
                try:
                    a.provision_hr(token,True)
                finally:
                    self.assertEqual(sql.call_count,1)
        with patch.object(a,'sql',side_effect=['99','']) as sql:
            a.provision_hr(TOKEN,True)
            self.assertTrue(sql.call_args.args[0].startswith('grant '))
            self.assertFalse((a.DATA/'hr-grant.pending').exists())
            sql.reset_mock()
            a.provision_hr(TOKEN,True)
            sql.assert_not_called()

    def test_missing_or_unsafe_tablespace(self):
        a = self.a
        for response in ('','DS_TS=BAD";','DS_TS=SYSTEM','DS_TS=SYSAUX'):
            with patch.object(a,'sql',return_value=response) as sql:
                with self.assertRaisesRegex(a.Stop,'hr_storage'):
                    a.provision_hr(TOKEN,False)
                self.assertEqual(sql.call_count,1)

    def test_only_numeric_error_crosses_boundary(self):
        a = self.a
        for stage in ('hr_create','hr_grant','hr_verify','hr_login'):
            for code in (0,1):
                result = Mock(stdout='private statement',stderr='ORA-00959: private data',returncode=code)
                with patch.object(a.subprocess,'run',return_value=result):
                    with self.assertRaisesRegex(a.Stop,'^'+stage+':ORA-00959$'):
                        a.sql('private statement',stage=stage)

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
                        'io.devstation.edition':'lite'}), State=dict(Running=running))
            responses = [json.dumps([info])] + ([] if running else ['started']) + [
                '127.0.0.1:1521','ACCOUNT_OPEN PDB_READY','LOGIN_OK TABLES_OK']
            with patch.object(helper,'pod',side_effect=responses), patch.object(
                    helper,'running',return_value=False), patch.object(helper.subprocess,'Popen') as launch:
                self.assertEqual(helper.launch(),'ready')
                launch.assert_called_once()
            self.assertEqual(json.loads(config.read_text())['connections'],[helper.ENTRY])


class DedicatedStorage(unittest.TestCase):
    def setUp(self):
        self.a = module(SRC/'install.py')

    def test_allocate_and_resume(self):
        a = self.a
        name = 'DS_HR_'+TOKEN.upper()
        with patch.object(a,'sql',side_effect=['DS_NONE','','DS_TS='+name,'DS_TS='+name]) as sql:
            self.assertEqual(a.hr_tablespace(TOKEN),name)
            self.assertEqual(a.hr_tablespace(TOKEN),name)
            self.assertEqual(sql.call_count,4)
            ddl = sql.call_args_list[1].args[0]
            self.assertIn('alter session set db_create_file_dest=',ddl)
            self.assertIn('maxsize 128M',ddl)
            self.assertNotIn('reuse',ddl.lower())
            self.assertEqual(sql.call_args_list[0],sql.call_args_list[2])

    def test_no_user_until_confirmed(self):
        a = self.a
        for response in ('DS_NONE','DS_TS=SYSTEM','', 'DS_TS=USERS'):
            with patch.object(a,'sql',side_effect=['DS_NONE','',response]) as sql:
                with self.assertRaisesRegex(a.Stop,'hr_allocate'):
                    a.provision_hr(TOKEN,False)
                self.assertEqual(sql.call_count,3)

    def test_ambiguous_or_failed_query_never_allocates(self):
        a = self.a
        for response in ('DS_NONE\nDS_TS=USERS',a.Stop('hr_storage:ORA-00942')):
            with patch.object(a,'sql',side_effect=[response]) as sql:
                with self.assertRaisesRegex(a.Stop,'hr_storage'):
                    a.hr_tablespace(TOKEN)
                self.assertEqual(sql.call_count,1)

    def test_invalid_volume_never_runs_sql(self):
        with patch.object(self.a,'sql') as sql:
            with self.assertRaisesRegex(self.a.Stop,'hr_volume'):
                self.a.hr_tablespace("bad'")
            sql.assert_not_called()
