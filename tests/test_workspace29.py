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

    def team_reply(self,*args,**kw):
        a=self.a
        agents=a.equilibrium_agents()['entries']
        if args[2]=='agents.list':
            return json.dumps(dict(agents=[dict(id=k,workspace=v['workspace']) for k,v in agents.items()]))
        agent=json.loads(args[args.index('--params')+1])['agentId']
        rows=[]
        for name in a.TEAM_SKILLS[agent] or (a.SKILL,):
            path=a.stack_root()/a.REPOS['skills']/name/'SKILL.md'
            path.parent.mkdir(parents=True,exist_ok=True)
            path.touch()
            rows.append(dict(name=name,eligible=True,modelVisible=agent!='reviewer',
                             blockedByAgentFilter=agent=='reviewer',filePath=str(path)))
        return json.dumps(dict(agentId=agent,workspaceDir=agents[agent]['workspace'],skills=rows))

    def test_live_team_filters_and_duplicates(self):
        a=self.a
        a.stack_root().mkdir()
        a.gateway_config()
        a.oc=self.team_reply
        self.assertEqual(a.team_report(),[])
        for field,value in [('blockedByAgentFilter',True),('modelVisible',False),
                            ('disabled',True),('filePath','other'),('blockedByAllowlist',True)]:
            def changed(*args,**kw):
                data=json.loads(self.team_reply(*args))
                if data.get('agentId')=='main':
                    data['skills'][1][field]=value
                return json.dumps(data)
            a.oc=changed
            self.assertEqual(a.team_report(),['main.grill-me'])
        def duplicate(*args,**kw):
            data=json.loads(self.team_reply(*args))
            if 'agents' in data:
                data['agents'].append(dict(data['agents'][0],id='duplicate'))
            return json.dumps(data)
        a.oc=duplicate
        self.assertEqual(a.team_report(),['main'])
        a.oc=lambda *args,**kw:'not JSON'
        self.assertEqual(a.team_report(),['gateway'])

    def test_policy_update_preserves_custom_text(self):
        a=self.a
        a.stack_root().mkdir()
        a.gateway_config()
        policy=a.HOME/'.openclaw/workspace/AGENTS.md'
        policy.write_text(a.MAIN_POLICY_215)
        a.gateway_config()
        self.assertIn('grill-with-docs',policy.read_text())
        policy.write_text('Custom text')
        a.gateway_config()
        self.assertEqual(policy.read_text(),'Custom text')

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
            if args[:2]==('gateway','call'):return self.team_reply(*args)
            if args[:2]==('skills','info'):return json.dumps(dict(name=a.SKILL,eligible=True))
            if args[:2]==('models','status'):return '{}'
            if args[0]=='health':return '{"ok":true}'
            return ''
        def service(*args):return args[0]!='cat'
        def mock_run(*args,**kw):
            if 'venv' in args: Path(args[-1]).mkdir(exist_ok=True)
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
        a.ADAPTIVE_PATCH=Path("desktop/src-tauri/src/adaptive-single.patch").read_text()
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
            self.assertEqual(set(agents['entries']),{'main'})
            self.assertEqual(agents['defaults']['subagents']['maxSpawnDepth'],1)
            self.assertFalse((a.HOME/'.openclaw/workspace-executor').exists())
            for key,effort in [('main','medium')]:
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

    def test_guided_link_rejects_ambiguous_and_existing_bindings(self):
        a=self.a
        a.stack_root().mkdir()
        row=dict(provider='openai',type='oauth',status='ok',profileId='openai:one')
        rows=[row]
        status={'auth':{'oauth':{'profiles':rows}}}
        self.assertEqual(a.automatic_reference(status),'openai:one')
        for other in (dict(row,profileId='openai:two'),dict(row,provider='other'),dict(row,type='api_key')):
            rows.append(other)
            self.assertIsNone(a.automatic_reference(status))
            rows.pop()
        a.oauth_env().write_text(a.oauth_line('openai:old'))
        self.assertIsNone(a.automatic_reference(status))
        self.assertEqual(a.oauth_env().read_text(),a.oauth_line('openai:old'))

    def test_guided_link_checks_active_profile_and_verifies_after_restart(self):
        a=self.a
        a.stack_root().mkdir()
        a.gateway_live=a.engine_ready=a.managed_equilibrium=lambda:True
        a.active_profile=lambda:'custom'
        a.own_unit=a.model_available=lambda key:True
        a.model_status=lambda:{'auth':{'oauth':{'profiles':[dict(provider='openai',
            type='oauth',status='ok',profileId='openai:one')]}}}
        calls=[]
        a.user_service=lambda *args:calls.append(args) or True
        a.workspace_status=lambda:dict(gateway=True,skills=True,account=a.oauth_env().exists())
        a.team_report=lambda:['missing']
        a.diagnostic_report=lambda result:{}
        with patch.object(a.os,'geteuid',return_value=1000):
            with self.assertRaisesRegex(a.Stop,'workspace_model'):
                a.workspace_action('guided-link')
            self.assertFalse(calls)
            a.active_profile=lambda:'equilibrio'
            result=a.workspace_action('guided-link')
            self.assertTrue(result['account'])
            self.assertFalse(result['skills'])
            self.assertEqual(result['teamIssues'],['missing'])
            self.assertEqual(calls,[('restart',a.GATE)])
            self.assertEqual(a.oauth_env().stat().st_mode & 0o777,0o600)
            with self.assertRaisesRegex(a.Stop,'workspace_model'):
                a.workspace_action('guided-link')
            self.assertEqual(len(calls),1)

    def test_login_checks_orchestrator_and_keeps_secrets_out(self):
        a=self.a
        a.stack_root().mkdir()
        a.gateway_config()
        a.user_service=lambda *args:args[0]!='cat'
        a.configure_unit(a.GATE)
        a.gateway_live=lambda:True
        allowed=[]
        def command(*args,**kwargs):
            if args[:2]==('models','status'):
                return json.dumps({'auth':{'oauth':{'profiles':[dict(provider='openai',type='oauth',
                    status='ok',profileId='openai:example',token='private-test-data')]}}})
            return json.dumps({'models':[{'key':a.ASTRA,'available':args[3] in allowed}]})
        a.oc=command
        with self.assertRaisesRegex(a.Stop,'workspace_model'):a.finish_login()
        self.assertFalse(a.oauth_env().exists())
        allowed.append('main')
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
        self.assertEqual(set(config['agents']['entries']),{'main'})
        config['agents']=a.equilibrium_agents(legacy=True)
        file=a.HOME/'.openclaw/openclaw.json'
        file.write_text(json.dumps(config))
        old=file.read_bytes()
        a.gateway_config()
        self.assertEqual(old,file.read_bytes())
        reviewer=config['agents']['entries']['reviewer']
        self.assertEqual(reviewer['tools']['allow'],['read'])
        self.assertEqual(reviewer['skills'],[])
        self.assertFalse(reviewer['tools']['elevated']['enabled'])
        self.assertIn('ADAPTIVE_REVIEW_AGENT=reviewer',a.unit_contents(a.GATE))
        self.assertNotIn('equilibrio-0.5.0.json',a.adaptive_launcher())
        reviewer['tools']['allow'].append('exec')
        (a.HOME/'.openclaw/openclaw.json').write_text(json.dumps(config))
        with self.assertRaisesRegex(a.Stop,'workspace_existing'):a.gateway_config()

    def prior_skills(self):
        a=self.a
        src=a.HOME/'Projetos'/a.REPOS['skills']
        dest=a.snapshot('skills')
        a.SKILLS_212=a.PINNED['skills'][1]
        (src/'file').write_text('updated')
        a.PINNED['skills']=('test',a.tree_digest(src))
        return dest

    def test_update_and_resume_marker(self):
        a=self.a
        dest=self.prior_skills()
        project=a.HOME/'.openclaw/workspace/personal'
        project.parent.mkdir(parents=True)
        project.write_text('private')
        a.snapshot('skills')
        self.assertEqual((dest/'file').read_text(),'updated')
        self.assertEqual((dest.parent/'skills-2.12.saved/file').read_text(),'skills')
        marker=dest.parent/'skills.sha'
        marker.write_text(a.SKILLS_212)
        a.snapshot('skills')
        self.assertEqual(marker.read_text(),a.PINNED['skills'][1])
        self.assertEqual(project.read_text(),'private')

    def test_update_refuses_local_edit_and_link(self):
        a=self.a
        dest=self.prior_skills()
        (dest/'file').write_text('local')
        with self.assertRaises(a.Stop):a.snapshot('skills')
        self.assertEqual((dest/'file').read_text(),'local')
        (dest/'file').write_text('skills')
        (dest.parent/'skills-2.12.saved').symlink_to(a.HOME)
        with self.assertRaises(a.Stop):a.snapshot('skills')

    def test_update_rolls_back_and_retries(self):
        a=self.a
        dest=self.prior_skills()
        with patch.object(a,'write_snapshot_marker',side_effect=OSError()):
            with self.assertRaises(OSError):a.snapshot('skills')
        self.assertEqual((dest/'file').read_text(),'skills')
        a.snapshot('skills')
        self.assertEqual((dest/'file').read_text(),'updated')

    def old_timer(self, version='2-15', frequency='daily'):
        a=self.a
        timer=a.unit_path(a.LEGACY_TIMER)
        timer.parent.mkdir(parents=True,exist_ok=True)
        timer.write_text('[Unit]\nDescription=DevStation backup schedule\n[Timer]\n'
                         f'OnCalendar={frequency}\nPersistent=true\n[Install]\nWantedBy=timers.target\n')
        binary=f'/usr/lib/devstation/beta-{version}/desktop'
        a.unit_path(a.LEGACY_UNIT).write_text('[Unit]\nDescription=DevStation encrypted OpenClaw backup\n'
            f'ConditionFileIsExecutable={binary}\n[Service]\nType=oneshot\nUMask=0077\nExecStart={binary} --cloud-due\n')
        return f'FragmentPath={timer}\nDropInPaths=\nActiveState=active\nUnitFileState=enabled'

    def test_retired_workspace_commands_cannot_run(self):
        a=self.a
        a.stack_root().mkdir()
        with patch.object(a.os,'geteuid',return_value=1000), patch.object(a,'run') as command:
            for action in ['backups','backup-create','backup-restore:abc','history','providers',
                           'provider-sync','provider-login:openai','project-new:x','projects','remote:{}']:
                with self.assertRaisesRegex(a.Stop,'selection'):
                    a.workspace_action(action)
            with self.assertRaisesRegex(a.Stop,'selection'):
                a.dispatch({'cloudBackup':{'op':'due'}})
            command.assert_not_called()

    def test_legacy_schedule_preserves_files_and_checks_shutdown(self):
        a=self.a
        self.assertEqual(a.legacy_schedule(),'none')
        for version,frequency in [('2-13','daily'),('2-15','weekly')]:
            current=self.old_timer(version,frequency)
            off=current.replace('=active','=inactive').replace('=enabled','=disabled')
            files=[a.unit_path(a.LEGACY_TIMER),a.unit_path(a.LEGACY_UNIT),a.HOME/'DevStation-Backups'/'copy']
            files[-1].parent.mkdir(exist_ok=True)
            files[-1].write_bytes(b'preserve')
            before=[p.read_bytes() for p in files]
            with patch.object(a.os,'geteuid',return_value=1000), patch.object(a,'run',side_effect=[current,current,off]), patch.object(a,'user_service',return_value=True) as controller:
                self.assertEqual(a.workspace_action('legacy-status'),'enabled')
                controller.assert_not_called()
                self.assertEqual(a.workspace_action('legacy-disable'),'off')
                controller.assert_called_once_with('disable','--now',a.LEGACY_TIMER)
            self.assertEqual([p.read_bytes() for p in files],before)

    def test_modified_schedule_and_overrides_are_never_disabled(self):
        a=self.a
        with patch.object(a.os,'geteuid',return_value=1000), patch.object(a,'user_service') as controller:
            current=self.old_timer()
            for result in (None,current.replace('DropInPaths=','DropInPaths=/tmp/other')):
                with patch.object(a,'run',return_value=result):
                    with self.assertRaisesRegex(a.Stop,'workspace_service'):
                        a.workspace_action('legacy-disable')
            a.unit_path(a.LEGACY_UNIT).write_text('custom')
            self.assertEqual(a.legacy_schedule(),'unknown')
            with self.assertRaisesRegex(a.Stop,'workspace_service'):
                a.workspace_action('legacy-disable')
            controller.assert_not_called()

    def test_no_false_success_when_timer_stays_active(self):
        a=self.a
        with patch.object(a.os,'geteuid',return_value=1000), patch.object(a,'run',return_value=self.old_timer()), patch.object(a,'user_service',return_value=True):
            with self.assertRaisesRegex(a.Stop,'workspace_service'):
                a.workspace_action('legacy-disable')

    def pairing(self, origin='http://127.0.0.1:18789/', expiry=4102444800000):
        return json.dumps(dict(browserUrl=origin+'#bootstrapToken=temporary-test&bootstrapProfile=owner&gatewayUrl=ws%3A%2F%2F127.0.0.1%3A18789',
                               browserBootstrapExpiresAtMs=expiry))

    def test_local_dashboard_actions_keep_pairing_out_of_commands_and_ipc(self):
        a=self.a
        a.stack_root().mkdir()
        with patch.object(a.os,'geteuid',return_value=1000), patch.object(a,'room_live',return_value=False), patch.object(a,'gateway_live',return_value=True), patch.object(a,'launch') as timer, patch.object(a,'run',return_value='') as opener, patch.object(a,'oc',return_value=self.pairing()) as cli:
            for action,route in [('open','/'),('settings','/settings/agents'),('open-providers','/settings/model-providers?connect=1')]:
                self.assertIs(a.workspace_action(action),True)
                self.assertEqual(cli.call_args.args,('dashboard','--json','--browser-only'))
                page=Path(timer.call_args.args[0][-1])
                self.assertEqual(page.stat().st_mode&0o777,0o600)
                self.assertEqual(page.parent.stat().st_mode&0o777,0o700)
                self.assertIn('http://127.0.0.1:18789'+route+'#bootstrapToken=temporary-test',page.read_text())
                self.assertEqual(opener.call_args.args,('/usr/bin/xdg-open',page.as_uri()))
                self.assertNotIn('temporary-test',str((timer.call_args,opener.call_args)))
            self.assertEqual(cli.call_count,3)

    def test_unavailable_gateway_never_opens_browser(self):
        a=self.a
        a.stack_root().mkdir()
        with patch.object(a.os,'geteuid',return_value=1000), patch.object(a,'gateway_live',return_value=False), patch.object(a,'open_dashboard') as launch:
            with self.assertRaisesRegex(a.Stop,'workspace_gateway'):
                a.workspace_action('settings')
            launch.assert_not_called()

    def test_rejects_invalid_or_expired_handoff(self):
        a=self.a
        for data in [None,'{}',self.pairing(expiry=1),self.pairing('https://example.org/'),
                     self.pairing().replace('bootstrapToken','token'),
                     self.pairing().replace('127.0.0.1%3A18789','example.org')]:
            with patch.object(a,'oc',return_value=data),patch.object(a,'launch') as launch:
                with self.assertRaisesRegex(a.Stop,'workspace_pairing'):
                    a.open_dashboard('settings')
                launch.assert_not_called()
        with self.assertRaisesRegex(a.Stop,'selection'):
            a.open_dashboard('https://example.org')

    def test_browser_failure_removes_private_file(self):
        a=self.a
        with patch.object(a,'oc',return_value=self.pairing()),patch.object(a,'launch') as timer,patch.object(a,'run',return_value=None):
            with self.assertRaisesRegex(a.Stop,'workspace_browser'):
                a.open_dashboard('open')
            self.assertFalse(Path(timer.call_args.args[0][-1]).exists())

    def test_multiple_auth_methods_only_export_public_summary(self):
        auth={'oauth':{'profiles':[
            dict(provider='google',type='oauth',status='ok',profileId='private-id'),
            dict(provider='broken',type='oauth',status='expired'),
            dict(provider='anthropic',type='api_key',status='static',token='private-token'),
            dict(provider='bad/provider',type='api_key',status='static')]},
            'providers':[dict(provider='openrouter',effective={'kind':'profiles'},profiles={'apiKey':1,'labels':['private']}),
                         dict(provider='local',effective={'kind':'env','detail':'private-value'})]}
        self.assertEqual(self.a.provider_summary({'auth':auth}),[
            dict(id='anthropic',methods=['api']),dict(id='google',methods=['oauth']),
            dict(id='local',methods=['environment']),dict(id='openrouter',methods=['api'])])
        self.assertIsNone(self.a.oauth_reference({'auth':auth}))

    def test_multiple_accounts_keep_existing_binding_without_picking_first(self):
        a=self.a
        a.stack_root().mkdir()
        data={'auth':{'oauth':{'profiles':[dict(provider='openai',type='oauth',status='ok',profileId='openai:'+name)
            for name in ['first','second']]}}}
        self.assertIsNone(a.oauth_reference(data))
        a.oauth_env().write_text(a.oauth_line('openai:second'))
        self.assertEqual(a.oauth_reference(data),'openai:second')

    def test_provider_query_failure_distinct_from_no_credentials(self):
        with patch.object(self.a,'oc',side_effect=['invalid','{"auth":{"providers":[]}}']):
            self.assertFalse(self.a.model_status())
            valid=self.a.model_status()
            self.assertTrue(valid)
            self.assertEqual(self.a.provider_summary(valid),[])
