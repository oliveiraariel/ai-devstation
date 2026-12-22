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
            a.PINNED[key]=("test",a.tree_digest(root))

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
        def mock_run(*args,**kw):
            if args[-1]=='--check-gateway':
                self.assertEqual(kw['extra_env']['ADAPTIVE_LOCAL_GATEWAY'],'1')
                return '{"gateway_authenticated":true}'
            if args[-1]=='--version':return '0.5.0'
            if 'agent-roles' in args:return '{"planner":"main","worker":"executor"}'
            if 'execution-profile' in args:
                return json.dumps(dict(default='equilibrio',require_authorized_override=True,
                    max_concurrency=3,worker_stall_overflow_slots=0,planner_model=a.ASTRA,
                    worker_model=a.ASTRA,planner_thinking='low',worker_thinking='low'))
            return ''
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
            agents=json.loads((a.HOME/'.openclaw/openclaw.json').read_text())['agents']
            self.assertEqual(agents['defaults']['authInheritance']['agentId'],'main')
            for key,effort in [('main','medium'),('executor','low')]:
                entry=agents['entries'][key]
                self.assertEqual(entry['thinkingDefault'],effort)
                self.assertEqual(entry['model']['primary'],a.ASTRA)
                self.assertFalse(entry['fastModeDefault'])
                self.assertTrue((Path(entry['workspace'])/'AGENTS.md').is_file())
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

    def test_login_checks_both_agents_and_keeps_secrets_out(self):
        a=self.a
        a.stack_root().mkdir()
        a.gateway_config()
        a.user_service=lambda *args:args[0]!='cat'
        a.configure_unit(a.GATE)
        a.gateway_live=lambda:True
        allowed=['main']
        def command(*args,**kwargs):
            if args[:2]==('models','status'):
                return json.dumps({'auth':{'oauth':{'profiles':[dict(provider='openai',type='oauth',
                    status='ok',profileId='openai:example',token='private-test-data')]}}})
            return json.dumps({'models':[{'key':a.ASTRA,'available':args[3] in allowed}]})
        a.oc=command
        with self.assertRaisesRegex(a.Stop,'workspace_model'):a.finish_login()
        self.assertFalse(a.oauth_env().exists())
        allowed.append('executor')
        with self.assertRaisesRegex(a.Stop,'workspace_model'):a.finish_login()
        allowed.append('reviewer')
        self.assertTrue(a.finish_login())
        self.assertTrue(a.connected())
        self.assertEqual(a.oauth_env().read_text(),'ADAPTIVE_OPENAI_OAUTH_PROFILE=openai:example\n')
        self.assertEqual(a.oauth_env().stat().st_mode&0o777,0o600)
        self.assertNotIn('private-test-data',a.unit_contents(a.GATE))

    def test_foreign_policy_is_preserved(self):
        a=self.a
        a.stack_root().mkdir()
        f=a.HOME/'.openclaw/workspace/AGENTS.md'
        f.parent.mkdir(parents=True)
        f.write_text('existing instructions')
        with self.assertRaisesRegex(a.Stop,'workspace_existing'):a.gateway_config()
        self.assertEqual(f.read_text(),'existing instructions')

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

    def test_bridge_needs_authenticated_rpc(self):
        a=self.a
        a.oc=lambda *args,**kw:json.dumps(dict(name=a.SKILL,eligible=True))
        for result in (None,'{}','{"ok":true}', '{"gateway_authenticated":false}', 'broken'):
            a.run=lambda *args,**kw:result
            self.assertFalse(a.bridge_live())

    def test_workspace_location(self):
        a=self.a
        self.assertEqual(a.stack_root().name,'workspace')
        legacy=a.DATA/'workspace-2.9'
        legacy.mkdir()
        (legacy/'equilibrio.enabled').touch()
        self.assertEqual(a.stack_root(),legacy)

    def test_clean_snapshot_does_not_clone_personal_projects(self):
        a=self.a
        a.shutil.rmtree(a.HOME/'Projetos')
        calls=[]
        def fetch(*args):
            calls.append(args)
            if 'init' in args:
                args[-1].mkdir()
            if 'checkout' in args:
                (args[2]/'file').write_text('adaptive')
        a.run=fetch
        root=a.snapshot('adaptive')
        self.assertEqual(root,a.stack_root()/a.REPOS['adaptive'])
        self.assertEqual(a.snapshot('adaptive'),root)
        self.assertFalse((a.HOME/'Projetos').exists())
        self.assertEqual(len(calls),3)
        self.assertIn('test',calls[1])

    def test_review_policy_and_profile_source(self):
        a=self.a
        a.stack_root().mkdir()
        a.gateway_config()
        config=json.loads((a.HOME/'.openclaw/openclaw.json').read_text())
        reviewer=config['agents']['entries']['reviewer']
        self.assertEqual(reviewer['tools']['allow'],['read'])
        self.assertEqual(reviewer['skills'],[])
        self.assertFalse(reviewer['tools']['elevated']['enabled'])
        self.assertIn('ADAPTIVE_REVIEW_AGENT=reviewer',a.unit_contents(a.GATE))
        self.assertNotIn('equilibrio-0.5.0.json',a.adaptive_launcher())
        reviewer['tools']['allow'].append('exec')
        (a.HOME/'.openclaw/openclaw.json').write_text(json.dumps(config))
        with self.assertRaisesRegex(a.Stop,'workspace_existing'):a.gateway_config()
