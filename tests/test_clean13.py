"""Offline regression checks for clean desktops, partial runs and cancellation."""
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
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
        with patch.object(a.os,'access',return_value=True), patch.object(a,'installed',return_value={}), patch.object(a,'apt_request') as run:
            self.assertTrue(a.needs_refresh(['git']))
            run.side_effect=a.Stop(a.apt_reason(100,b'Temporary failure resolving mirror'))
            with self.assertRaisesRegex(a.Stop,'apt_dns'):
                a.refresh_index(['git'],'install')
            self.assertFalse(a.apt_refresh_recent())
            run.side_effect=None
            a.refresh_index(['git'],'install')
            self.assertTrue(a.apt_refresh_recent())
            # A later operation needs a new refresh even when a marker exists.
            self.assertTrue(a.needs_refresh(['git']))
            self.assertEqual(run.call_args.args[0],dict(ids=['git'],action='install'))
            run.side_effect=a.Stop(a.apt_reason(100,b'404 Not Found'))
            with self.assertRaisesRegex(a.Stop,'apt_stale'):
                a.refresh_index(['git'],'install')
            self.assertFalse(a.apt_refresh_recent())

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
        events=[]
        a.ACTIVE=(events.append, {})
        credentials=a.DATA/'oracle-hr.txt'
        credentials.write_text('127.0.0.1:1521/FREEPDB1\nHR\nhr\n')
        credentials.chmod(0o600)
        info='[{"Config":{"Labels":{"io.devstation.study":"1","io.devstation.storage":"123456789abc"}},"Mounts":[{"Name":"devstation-data-123456789abc","Destination":"/opt/oracle/oradata"}],"State":{"Running":true}}]'
        with patch.object(a,'run',side_effect=[info,'127.0.0.1:1521','', 'Service "freepdb1" has 1 instance(s).\n Instance "FREE", status READY','LOGIN_OK','success']) as run, patch.object(a.time,'sleep') as wait, patch.object(a,'sql',side_effect=['DS_READY','HR_FOUND','HR_EMPTY','HR_READY','HR_OK']),patch.object(a,'read_url') as fetch:
            self.assertEqual(a.oracle(a.HR),'done')
            self.assertEqual([e['task'] for e in events], ['database','checkHR','scripts','scripts','listener','hrLogin','schema','checkHR'])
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
        with patch.object(a.os,'access',return_value=True),patch.object(a,'apt_request') as run:
            for status,out,reason in [(126,b'','apt_auth'),(100,b'NO_PUBKEY','apt_signature'),(100,b'certificate verification failed','apt_tls')]:
                run.side_effect=a.Stop(a.apt_reason(status,out))
                with self.assertRaisesRegex(a.Stop,reason):
                    a.refresh_index(['git'],'install')
            self.assertFalse((a.DATA/'apt-refresh-v1').exists())

    def test_successful_refresh_is_required_and_does_not_skip_revision_check(self):
        a=self.a
        req=dict(ids=['git'],dependencies={},afterRefresh=True)
        with patch.object(a.os,'geteuid',return_value=1001),patch.object(a,'needs_refresh',return_value=True),patch.object(a,'preview',return_value=dict(rows=[],revision='current')) as review,patch.object(a,'apply') as apply:
            self.assertTrue(a.dispatch(req)['prepareLinux'])
            review.assert_not_called()
            with self.assertRaisesRegex(a.Stop,'changed'):
                a.dispatch(dict(req,revision='current'))
            apply.assert_not_called()
            (a.DATA/'apt-refresh-v1').touch()
            self.assertEqual(a.dispatch(req)['revision'],'current')
            with self.assertRaisesRegex(a.Stop,'changed'):
                a.dispatch(dict(req,revision='old'))
            apply.assert_not_called()
            a.dispatch(dict(req,revision='current'))
            apply.assert_called_once()

    def test_maintenance_prepares_before_planning_even_for_installed_packages(self):
        a=self.a
        versions={'curl':'1','firefox':'2','python3':'3.12'}
        with patch.object(a.os,'geteuid',return_value=1001),patch.object(a,'EDITOR',{},create=True),patch.object(a,'installed',side_effect=lambda names:{p:versions[p] for p in names if p in versions}),patch.object(a,'maintenance',return_value={'revision':'reviewed'}) as maintain:
            for action in ('update','reinstall'):
                with self.subTest(action=action):
                    req=dict(ids=['curl','Firefox','python3'],action=action)
                    maintain.reset_mock()
                    self.assertTrue(a.dispatch(req)['prepareLinux'])
                    maintain.assert_not_called()
                    (a.DATA/'apt-refresh-v1').touch()
                    self.assertEqual(a.dispatch(dict(req,afterRefresh=True))['revision'],'reviewed')
                    maintain.assert_called_once()
                    # A new operation cannot reuse the marker to bypass refresh.
                    self.assertTrue(a.dispatch(req)['prepareLinux'])

    def test_non_apt_maintenance_does_not_require_admin_refresh(self):
        a=self.a
        with patch.object(a,'installed',return_value={}):
            self.assertFalse(a.needs_refresh(['Bruno'],'update'))
            self.assertFalse(a.needs_refresh(['Bruno'],'install'))
            self.assertFalse(a.needs_refresh(['Firefox'],'update'))
        with patch.object(a,'installed',return_value={'git':'1'}):
            self.assertFalse(a.needs_refresh(['git'],'install'))
            self.assertTrue(a.needs_refresh(['git'],'update'))
