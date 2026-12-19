"""Offline regression checks for clean desktops, partial runs and cancellation."""
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock
from test_batch import module
from src.editor import provider

ROOT = Path('desktop/src-tauri/src')

class CleanDesktop(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.a = module(ROOT/'install.py')
        self.a.DATA = self.a.HOME = Path(self.tmp.name)

    def test_refresh_only_after_success(self):
        a = self.a
        with patch.object(a.os,'access',return_value=True), patch.object(a,'installed',return_value={}), patch.object(a.subprocess,'run') as run:
            self.assertTrue(a.needs_refresh(['git']))
            run.return_value=Mock(returncode=100,stdout=b'Temporary failure resolving mirror')
            self.assertEqual(a.refresh_index(),{'warning':'apt_dns'})
            self.assertTrue(a.needs_refresh(['git']))
            run.return_value=Mock(returncode=0)
            a.refresh_index()
            self.assertFalse(a.needs_refresh(['git']))
            self.assertIn('--error-on=any',run.call_args.args[0])

    def test_no_curl_uses_bounded_https(self):
        dest = self.a.HOME/'download'
        with patch.object(provider.os,'access',return_value=False), patch('urllib.request.build_opener') as build:
            for limit in [4,3]:
                stream=io.BytesIO(b'code')
                stream.status=200
                build.return_value.open.return_value=stream
                if limit==4:
                    provider.download(provider.API,dest,limit)
                    self.assertEqual(dest.read_bytes(),b'code')
                else:
                    with self.assertRaises(provider.Stop):
                        provider.download(provider.API,dest,limit)

    def test_stop_does_not_launch_next_tool(self):
        a = self.a
        a.STOP_FILE=a.HOME/'stop-id'
        rows=[dict(id=name,route='Flatpak',state='pending') for name in ['Bruno','Chromium']]
        def execute(item,work):
            a.STOP_FILE.touch()
            return 'present'
        with patch.object(a,'execute',side_effect=execute) as run:
            a.apply(dict(rows=rows),lambda r:None,False,{})
            self.assertEqual(run.call_count,1)
            self.assertEqual([r['state'] for r in rows],['present','stopped'])

    def test_hr_waits_for_listener_then_resumes_empty_lab_without_network(self):
        a = self.a
        a.HR_BUNDLE={p.stem:p.read_text() for p in (ROOT/'hr').glob('*.sql')}
        credentials=a.DATA/'oracle-hr.txt'
        credentials.write_text('127.0.0.1:1521/FREEPDB1\nHR\nhr\n')
        credentials.chmod(0o600)
        info='[{"Config":{"Labels":{"io.devstation.study":"1","io.devstation.storage":"123456789abc"}},"Mounts":[{"Name":"devstation-data-123456789abc","Destination":"/opt/oracle/oradata"}],"State":{"Running":true}}]'
        with patch.object(a,'run',side_effect=[info,'127.0.0.1:1521','', 'Service "freepdb1" has 1 instance(s).\n Instance "FREE", status READY','LOGIN_OK','success']) as run, patch.object(a.time,'sleep') as wait, patch.object(a,'sql',side_effect=['DS_READY','HR_FOUND','HR_EMPTY','HR_READY','HR_OK']),patch.object(a,'read_url') as fetch:
            self.assertEqual(a.oracle(a.HR),'done')
            wait.assert_called_once()
            fetch.assert_not_called()
            self.assertIn('CREATE TABLE employees',run.call_args.kwargs['data'])
            self.assertIn('INSERT INTO employees',run.call_args.kwargs['data'])

    def test_partial_hr_is_preserved(self):
        a=self.a
        with patch.object(a,'run',return_value='[{"Config":{"Labels":{"io.devstation.study":"1","io.devstation.storage":"123456789abc"}},"Mounts":[{"Name":"devstation-data-123456789abc","Destination":"/opt/oracle/oradata"}],"State":{"Running":true}}]') as run, patch.object(a,'sql',side_effect=['DS_READY','HR_FOUND','HR_PARTIAL']),self.assertRaisesRegex(a.Stop,'hr_partial'):
            a.oracle(a.HR)
        self.assertEqual(run.call_count,1)

    def test_refusal_and_invalid_signature_never_use_partial_update(self):
        a=self.a
        with patch.object(a.os,'access',return_value=True),patch.object(a.subprocess,'run') as run:
            for status,out,reason in [(126,b'','apt_auth'),(100,b'NO_PUBKEY','apt_signature'),(100,b'certificate verification failed','apt_tls')]:
                run.return_value=Mock(returncode=status,stdout=out)
                with self.assertRaisesRegex(a.Stop,reason):
                    a.refresh_index()
            self.assertFalse((a.DATA/'apt-refresh-v1').exists())

    def test_partial_refresh_does_not_loop_or_skip_revision_check(self):
        a=self.a
        req=dict(ids=['git'],dependencies={},afterRefresh=True)
        with patch.object(a.os,'geteuid',return_value=1001),patch.object(a,'needs_refresh',return_value=True),patch.object(a,'preview',return_value=dict(rows=[],revision='current')),patch.object(a,'apply') as apply:
            self.assertEqual(a.dispatch(req)['revision'],'current')
            with self.assertRaisesRegex(a.Stop,'changed'):
                a.dispatch(dict(req,revision='old'))
            apply.assert_not_called()
            a.dispatch(dict(req,revision='current'))
            apply.assert_called_once()
