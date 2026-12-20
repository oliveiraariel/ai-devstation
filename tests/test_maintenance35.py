"""Regression tests for reviewed multi-selection and honest progress."""
import tempfile
import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from test_batch import module


class Maintenance(TestCase):
    def setUp(self):
        a=self.a=module('desktop/src-tauri/src/install.py')
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        a.HOME=Path(temp.name)
        a.DATA=a.HOME/'.local/share/ai-devstation'
        a.BIN=a.HOME/'.local/bin'

    def test_no_blind_installs(self):
        a=self.a
        with patch.object(a,'installed',return_value={}),patch.object(a,'run',return_value=''):
            for action in ('update','reinstall'):
                plan=a.maintenance(dict(ids=['git','Oracle HR'],action=action),self.fail)
                self.assertTrue(all(r['state']=='blocked' for r in plan['rows']))
            with self.assertRaises(a.Stop):
                a.maintenance(dict(ids=['--bad'],action='update'),self.fail)

    def test_apt_review_version_and_single_authorization(self):
        a=self.a
        for action in ['update','reinstall']:
            local={'curl':'1','wget':'1'}
            new='2' if action=='update' else '1'
            def run(path,*args,**opts):
                if path.endswith('apt-cache'):
                    return ''.join(k+':\n  Candidate: 2\n' for k in local)
                if path.endswith('dpkg'):
                    return ''
                if path.endswith('apt-get'):
                    self.assertIn('--no-remove',args)
                    self.assertEqual('--reinstall' in args, action=='reinstall')
                    return ''.join('Inst '+k+' [1] ('+new+' official)\n' for k in local)
                self.fail(str(path))
            with patch.object(a,'installed',side_effect=lambda names:{n:local[n] for n in names}),patch.object(a,'run',side_effect=run),patch.object(a,'apt_run',side_effect=lambda *args:local.update(curl=new,wget=new)) as apply:
                req=dict(ids=['curl','wget'],action=action)
                plan=a.maintenance(req,self.fail)
                self.assertEqual(plan['packages'],['curl='+new,'wget='+new])
                apply.assert_not_called()
                with self.assertRaisesRegex(a.Stop,'changed'):
                    a.maintenance(dict(req,revision='wrong'),self.fail)
                result=a.maintenance(dict(req,revision=plan['revision']),lambda _:None)
                self.assertEqual(apply.call_count,1)
                self.assertEqual([r['state'] for r in result['rows']],['done','done'])
                self.assertEqual(a.history()[0]['operation'],action)

    def test_reject_apt_removal(self):
        with patch.object(self.a,'run',return_value='Remv git\nInst curl [1] (2 repo)'):
            with self.assertRaisesRegex(self.a.Stop,'apt_resolution'):
                self.a.apt_maintenance(['curl=2'],False)

    def test_guides_read_metadata(self):
        a=self.a
        a.BIN.mkdir(parents=True)
        f=a.BIN/'dart'
        f.write_text('exit 1')
        f.chmod(0o700)
        self.assertTrue(a.guide_presence('Dart',[])[0])
        self.assertFalse(a.guide_presence('JUnit',[])[0])
        with patch.object(a,'scan_cmd',return_value='curl ii 1.0'):
            rows={r['id']:r for r in a.scan_catalog()}
            self.assertTrue(all(rows[k]['presence']!='Unknown' for k in a.GUIDE))
            self.assertEqual(rows['Dart']['presence'],'Present')

    def test_real_status_pipe_without_raw_output(self):
        a=self.a
        events=[]
        a.ACTIVE=(events.append,{'id':'curl','state':'running'})
        a.stream_operation(['/usr/bin/printf','dlstatus:1:44.2:sensitive\npmstatus:curl:76:secret\nCopying blob abc\n'],5)
        self.assertEqual([e.get('percent') for e in events],[44,76,None])
        self.assertEqual(events[-1]['layers'],1)
        self.assertNotIn('secret',json.dumps(events))

    def test_apt_progress_with_architecture_and_private_details(self):
        a=self.a
        events=[]
        a.ACTIVE=(events.append,{'phase':'apt'})
        a.stream_operation(['/usr/bin/printf','dlstatus:1:28.3:private\npmstatus:git:amd64:40:Unpacking git\npmstatus:git:60:Configuring git\npmstatus:git:90:Installed git\n'],5)
        self.assertEqual([e['task'] for e in events],['download','unpack','configure','installed'])
        self.assertEqual([e.get('package') for e in events],[None,'git','git','git'])
        self.assertNotIn('private',json.dumps(events))

    def test_preserve_on_replacement_error(self):
        a=self.a
        con=a.db()
        self.addCleanup(con.close)
        root,menu=a.paths(a.DESKTOP)
        root.mkdir()
        menu.parent.mkdir()
        menu.write_text('menu')
        (root/'file').write_text('original')
        row=dict(id=a.DESKTOP,signature=a.footprint(a.DESKTOP))
        with patch.object(a,'install_desktop',side_effect=a.Stop('network')):
            with self.assertRaises(a.Stop):
                a.replace_managed(row,con,'reinstall')
        self.assertEqual(menu.read_text(),'menu')
        self.assertEqual((root/'file').read_text(),'original')

    def test_selected_removal_excludes_others(self):
        a=self.a
        with patch.object(a,'inspect_removal',side_effect=lambda k,*args:dict(id=k,state='pending',route='APT')):
            r=a.removal(dict(profile='single',ids=['git','curl'],dependencies={}),self.fail)
        self.assertEqual([row['id'] for row in r['rows']],['git','curl'])

    def test_python_distro_revision_matches_plan(self):
        a=self.a
        names=['python3.12-minimal','python3.12','python3']
        old='3.12.3-1ubuntu0.9'
        new='3.12.3-1ubuntu0.18'
        local={names[0]:old,names[1]:old,'python3':'3.12.3-0ubuntu2','curl':'1'}
        policy=dict(local,curl='2')
        real=a.run
        def run(path,*args,**opts):
            if path.endswith('dpkg-query'):
                return ''.join(f'{k} ii {v}\n' for k,v in local.items())
            if path.endswith('apt-cache'):
                return ''.join(f'{k}:\n  Candidate: {v}\n' for k,v in policy.items())
            if path.endswith('dpkg'):
                return real(path,*args,**opts)
            if path.endswith('apt-get'):
                return ''.join('Inst '+k+' ['+local[k]+'] ('+v+' distro)\n'
                               for k,v in (x.split('=') for x in args if '=' in x))
            return None
        def view(system=True):
            return a.merge_catalog([dict(id='python3',source='--version',version='3.12.3',
                                         presence='Present',systemPython=system)])[0]
        with patch.object(a,'run',side_effect=run),patch.object(a,'python_packages',return_value=names):
            self.assertEqual(view()['freshness'],'Same')
            self.assertEqual(view()['version'],old)
            req=dict(ids=['python3','curl'],action='update')
            self.assertEqual(a.maintenance(req,self.fail)['packages'],['curl=2'])
            policy[names[1]]=new
            self.assertEqual(view()['candidate'],new)
            self.assertEqual(view()['freshness'],'Outdated')
            self.assertIsNone(view(False)['candidate'])
            policy[names[0]]=new
            self.assertEqual(a.maintenance(req,self.fail)['packages'],
                             sorted(['curl=2',names[0]+'='+new,names[1]+'='+new]))
            reinstall=a.maintenance(dict(ids=['python3'],action='reinstall'),self.fail)
            self.assertEqual(reinstall['packages'],sorted(k+'='+local[k] for k in names))
            local.update(policy)
            self.assertEqual(view()['freshness'],'Same')
