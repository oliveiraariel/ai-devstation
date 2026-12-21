"""Integration tests for the native, local OpenClaw profile. No network or live credentials."""
import json
import tempfile
from pathlib import Path
import types
import unittest
from unittest.mock import patch


class Workspace(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.a=a=types.ModuleType('adapter')
        for name in ('workspace','shortcuts','install'):
            exec(Path('desktop/src-tauri/src',name+'.py').read_text(),a.__dict__)
        a.HOME=Path(tmp.name)
        a.DATA=a.HOME/'.local/share/ai-devstation'
        a.NODE=a.DATA/'node'
        a.BIN=a.HOME/'.local/bin'
        a.BIN.mkdir(parents=True)
        a.DATA.mkdir(parents=True)
        a.NODE.joinpath('bin').mkdir(parents=True)
        (a.BIN/'openclaw').touch()
        (a.NODE/'bin/node').touch()
        for key,repo in a.REPOS.items():
            root=a.HOME/'Projetos'/repo
            root.mkdir(parents=True)
            (root/'file').write_text(key)
            a.SNAPSHOTS[key]=a.tree_digest(root)

    def test_full_profile_runs_after_repositories_and_can_be_removed(self):
        a=self.a
        config=json.loads(Path('desktop/src/profiles.json').read_text())
        deps={c['id']:c['dependencies'] for c in config['choices']}
        ids=[]
        def add(k):
            if k in ids:return
            ids.append(k)
            for dep in deps[k]: add(dep)
        for item in next(p['items'] for p in config['presets'] if p['id']=='adaptive'):add(item)
        self.assertEqual(len(ids),15)
        events=[]
        def fake_oc(*args,**kw):
            if args[:2]==('skills','info'):return json.dumps(dict(name=a.SKILL,eligible=True))
            if args[:2]==('models','status'):return '{}'
            if args[0]=='health':return '{"ok":true}'
            return ''
        def service(*args):return args[0]!='cat'
        def mock_run(*args,**kw):return '0.5.0' if args[-1]=='--version' else ''
        a.run=mock_run
        a.oc=fake_oc
        a.user_service=service
        a.room_live=lambda:a.own_unit(a.ROOM)
        a.installed=lambda names:dict.fromkeys(names,'1')
        a.apt_selection=lambda *args:([],a.AptChanges(),{})
        a.execute=lambda *args:'present'
        for loop in range(2):
            plan=a.preview(ids)
            result=a.apply(plan,lambda row:events.append(row.copy()),True,deps,'adaptive')
            rows=result['rows']
            self.assertEqual([r['id'] for r in rows[-2:]],['gateway','bridge'])
            self.assertTrue(all(r['state'] in ('done','present') for r in rows),rows)
            self.assertTrue(rows[-1]['needsLogin'])
            self.assertTrue(a.bridge_live())
            self.assertEqual((a.BIN/'adaptive-orchestrator').read_text(), a.adaptive_launcher())
            self.assertTrue(a.gateway_live())
            self.assertTrue(a.own_unit(a.ROOM))
            self.assertIn('DO_NOT_TRACK=1',a.unit_contents(a.GATE))
            token=a.HOME/'.openclaw/secrets/adaptive-gateway-token.txt'
            self.assertEqual(token.stat().st_mode&0o777,0o600)
            self.assertNotIn(token.read_text(),str(events)+str(rows)+a.unit_contents(a.GATE))
            if not loop:first=token.read_text()
            self.assertEqual(first,token.read_text())
            request=dict(profile='adaptive',dependencies=deps,ids=ids)
            check=a.removal(request,events.append)
            result=a.removal(dict(request,revision=check['revision']),events.append)
            self.assertFalse(a.unit_path(a.GATE).exists(),result)
            self.assertFalse(a.unit_path(a.ROOM).exists(),result)
            self.assertEqual(first,token.read_text())
            self.assertTrue((a.HOME/'Projetos'/a.REPOS['skills']/'file').is_file())
        self.assertIn('pip',[e.get('task') for e in events])

    def test_cli_does_not_replace_user_command(self):
        a=self.a
        cli=a.BIN/'adaptive-orchestrator'
        cli.write_text('owned by user')
        with self.assertRaises(a.Stop):
            a.ensure_adaptive_cli()
        self.assertEqual(cli.read_text(),'owned by user')

    def test_changed_source_or_symlink_refused(self):
        a=self.a
        root=a.HOME/'Projetos'/a.REPOS['adaptive']
        (root/'file').write_text('modified')
        with self.assertRaisesRegex(a.Stop,'workspace_source'):a.snapshot('adaptive')
        (root/'link').symlink_to('/etc/passwd')
        with self.assertRaisesRegex(a.Stop,'workspace_source'):a.snapshot('adaptive')

    def test_foreign_config_and_service_preserved(self):
        a=self.a
        cfg=a.HOME/'.openclaw/openclaw.json'
        cfg.parent.mkdir()
        cfg.write_text('{"existing":true}')
        with self.assertRaisesRegex(a.Stop,'workspace_existing'):a.gateway_config()
        self.assertEqual(cfg.read_text(),'{"existing":true}')
        f=a.unit_path(a.GATE)
        f.parent.mkdir(parents=True)
        f.write_text('external')
        for call in (a.configure_unit,a.remove_unit):
            with self.assertRaisesRegex(a.Stop,'workspace_existing'):call(a.GATE)
        self.assertEqual(f.read_text(),'external')

    def test_auth_and_bridge_are_verified(self):
        a=self.a
        a.oc=lambda *args,**kwargs:json.dumps(dict(name=a.SKILL,eligible=False))
        self.assertFalse(a.bridge_live())
        self.assertFalse(a.connected())
        status={'defaultModel':'openai/example','auth':{'oauth':{'providers':[{'provider':'openai','status':'ok'}]}}}
        a.oc=lambda *args,**kwargs:json.dumps(status)
        self.assertTrue(a.connected())
        status['auth']['oauth']['providers'][0]['status']='expired'
        self.assertFalse(a.connected())
