"""Exercise the same unprivileged interpreter as the desktop, with isolated services."""
import json
from pathlib import Path
import shutil
import tempfile
import types
import unittest
from unittest.mock import Mock


class Profiles(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        a=self.a=types.ModuleType('adapter')
        for name in ('workspace','role_profiles','shortcuts','install'):
            exec(Path('desktop/src-tauri/src',name+'.py').read_text(),a.__dict__)
        a.HOME=Path(tmp.name).resolve()
        a.DATA=a.HOME/'.local/share/ai-devstation'
        a.BIN=a.HOME/'.local/bin'
        a.stack_root().mkdir(parents=True)
        a.gateway_config()
        self.config=a.HOME/'.openclaw/openclaw.json'
        self.original=self.config.read_bytes()
        self.policy=a.HOME/'.openclaw/workspace/AGENTS.md'
        (a.stack_root()/'adaptive.sha').write_text(a.PINNED['adaptive'][1])
        for fn in ('engine_ready','own_unit','bridge_live','gateway_live','configure_equilibrium',
                   'gateway_idle','gateway_stop','gateway_start','oc'):
            setattr(a,fn,Mock(return_value=True))
        a.oauth_reference=Mock(return_value='openai:local')
        a.gateway_rpc=Mock(return_value=dict(status='ready',activeCount=0,suspensionId='test'))
        a.provider_json=Mock(return_value=dict(models=[
            dict(provider='openai',id=a.ASTRA.split('/')[1],available=True,thinkingLevels=[dict(id='medium'),dict(id='low')]),
            dict(provider='other',id='code',available=True,thinkingLevels=[dict(id='high'),dict(id='xhigh',fallback=True)]),
            dict(provider='other',id='gone',available=False,thinkingLevels=[dict(id='high')])]))
        self.contract=a.adaptive_contract
        a.adaptive_contract=Mock(side_effect=lambda op,root=None,**kw:
            {'validated':len(kw['profiles'])} if op=='validate' else {'groups':{}})
        self.item=a.profile_default()
        self.item['name']='Estudos'
        self.item['routes']['chat']=dict(model='other/code',thinking='high')

    def act(self,op,**data):
        return self.a.profile_action(dict(op=op,data=data))

    def save(self):
        return self.act('save',profile=self.item)['selected']

    def activate(self,key):
        return self.act('activate',id=key,profile=self.item,authorized=True)

    def test_equilibrio_214_needs_consent_and_catalog_before_activation(self):
        a = self.a
        item = self.act('list')['suggested']
        key = self.act('save',profile=item)['selected']
        self.assertEqual(a.active_profile(),'equilibrio')
        with self.assertRaisesRegex(a.Stop,'profile_consent'):
            self.act('activate',id=key,profile=item)
        with self.assertRaisesRegex(a.Stop,'profile_model'):
            self.act('activate',id=key,profile=item,authorized=True)
        a.gateway_stop.assert_not_called()
        self.assertEqual(self.config.read_bytes(),self.original)
        self.assertEqual(a.active_profile(),'equilibrio')

    def test_equilibrio_214_agent_defaults_and_project_routes(self):
        a = self.a
        a.provider_json.return_value['models'].append(dict(
            provider='openai',id='gpt-6.1-sol',available=True,thinkingLevels=[dict(id='low')]))
        self.policy.write_text(a.profile_policy_213())
        self.item = self.act('list')['suggested']
        self.activate(self.save())
        agents = json.loads(self.config.read_text())['agents']
        routes = json.loads((a.profile_dir()/(a.profile_revision()+'.json')).read_text())['routes']
        for role in ('chat','worker1','worker2','worker3'):
            self.assertEqual(routes[role],dict(model='openai/gpt-6.1-sol',thinking='low'))
        for role in ('planner','reviewer','specialist','direct'):
            self.assertEqual(routes[role],dict(model=a.ASTRA,thinking='medium'))
        self.assertEqual(self.config.read_bytes(), self.original)
        self.assertEqual(self.policy.read_text(),a.profile_policy())

    def test_catalog_omits_fallback_efforts_and_unavailable_routes(self):
        data=self.act('list')
        self.assertEqual(data['models']['other/code'],['high'])
        self.assertNotIn('other/gone',data['models'])
        self.assertEqual(data['active'],'equilibrio')

    def test_gateway_cold_start_waits_for_metadata_and_maintenance(self):
        a=self.a
        a.time=Mock(monotonic=Mock(return_value=1))
        a.provider_json.side_effect=[{}, {}, {}, a.provider_json.return_value]
        self.assertIn('other/code',a.profile_catalog())
        a.gateway_rpc.side_effect=[dict(status='busy',activeCount=1,blockers=[
            dict(kind='root-request',message='1 active gateway request(s): runtime:session-cold-storage')]),
            dict(status='ready',activeCount=0,suspensionId='test')]
        self.assertEqual(a.profile_lease()['status'],'ready')
        a.time.sleep.assert_called_with(20)
        a.gateway_stop.assert_not_called()

    def test_edit_duplicate_delete_and_reopen(self):
        key=self.save()
        self.item['purpose']='code'
        self.act('save',id=key,profile=self.item)
        self.item['name']='Novo'
        other=self.save()
        self.act('delete',id=other)
        self.assertEqual(self.act('list')['profiles'][key]['purpose'],'code')
        self.assertNotIn(other,self.act('list')['profiles'])

    def test_import_cannot_authorize_billing_or_add_credentials(self):
        for field in ('apiKey','token','authorized'):
            with self.assertRaisesRegex(self.a.Stop,'profile_invalid'):
                self.act('save',profile={**self.item,field:'no'})
        self.item['routes']['worker2']['credential']='no'
        with self.assertRaisesRegex(self.a.Stop,'profile_invalid'):
            self.save()

    def test_requires_explicit_consent_and_matching_revision(self):
        key=self.save()
        with self.assertRaisesRegex(self.a.Stop,'profile_consent'):
            self.act('activate',id=key,profile=self.item,authorized=1)
        self.item['name']='Stale'
        with self.assertRaisesRegex(self.a.Stop,'profile_invalid'):
            self.activate(key)
        self.a.gateway_stop.assert_not_called()

    def test_activation_and_equilibrio_preserve_review_and_prior_revision(self):
        a=self.a
        key=self.save()
        self.activate(key)
        self.assertEqual(a.active_profile(),key)
        self.assertTrue(a.connected())
        settings=json.loads(self.config.read_text())['agents']
        self.assertEqual(self.config.read_bytes(),self.original)
        self.assertEqual(settings['entries']['reviewer'],a.equilibrium_agents()['entries']['reviewer'])
        self.assertEqual(settings['defaults']['subagents']['maxConcurrent'],3)
        revision=a.profile_dir()/(a.profile_revision()+'.json')
        for op in ('save','delete'):
            with self.assertRaisesRegex(a.Stop,'profile_locked'):
                self.act(op,id=key,profile=self.item)
        self.act('activate',id='equilibrio',profile=a.profile_default())
        self.assertEqual(a.active_profile(),'equilibrio')
        self.assertEqual(json.loads(self.config.read_text())['agents'],a.equilibrium_agents())
        self.assertEqual(self.policy.read_text(),a.MAIN_POLICY)
        self.act('delete',id=key)
        self.assertTrue(revision.is_file())
        self.assertNotIn('openai:local',revision.read_text())

    def test_legacy_chat_preferences_do_not_override_native_settings(self):
        a=self.a
        self.item["routes"]["chat"]=dict(model="other/gone",thinking="high")
        conf=json.loads(self.config.read_text())
        conf["agents"]["entries"]["main"]["thinkingDefault"]="high"
        self.config.write_text(json.dumps(conf))
        before=self.config.read_bytes()
        self.activate(self.save())
        self.assertEqual(self.config.read_bytes(),before)

    def test_unavailable_or_unsupported_requires_replacement(self):
        for model,level in [('other/gone','high'),('other/code','xhigh')]:
            self.item['routes']['planner']=dict(model=model,thinking=level)
            self.item['name']=level
            with self.assertRaisesRegex(self.a.Stop,'profile_model'):
                self.activate(self.save())
        self.a.gateway_stop.assert_not_called()

    def test_gateway_failure_rolls_back_all_files(self):
        a=self.a
        a.bridge_live.return_value=False
        with self.assertRaisesRegex(a.Stop,'backup_reverted'):
            self.activate(self.save())
        self.assertEqual(a.active_profile(),'equilibrio')
        self.assertEqual(self.config.read_bytes(),self.original)
        self.assertEqual(self.policy.read_text(),a.MAIN_POLICY)
        self.assertEqual(a.gateway_start.call_count,2)

    def test_busy_gateway_releases_lease(self):
        a=self.a
        a.gateway_rpc.return_value.update(activeCount=1)
        with self.assertRaisesRegex(a.Stop,'backup_busy'):
            self.activate(self.save())
        a.gateway_rpc.assert_called_with('resume',dict(suspensionId='test'))
        a.gateway_stop.assert_not_called()

    def test_verification_log_excludes_prompts_and_auth(self):
        a=self.a
        path=a.HOME/'.local/state/adaptive-ai-orchestrator/model-routing-history.jsonl'
        path.parent.mkdir(parents=True)
        row=dict(event='model-verified',timestamp='2026-12-27T10:15:05+00:00',role='worker3',model='other/code')
        path.write_text(json.dumps(dict(row,token='private',prompt='private'))+'\ninvalid')
        del row['event']
        self.assertEqual(self.act('list')['verified'],[row])

    def test_rejected_contract_never_persists(self):
        a=self.a
        a.adaptive_contract=self.contract
        a.run=Mock(return_value='{"version":1,"result":{"validated":1}}')
        with self.assertRaisesRegex(a.Stop,'profile_invalid'):
            self.act('save',profile=dict(self.item,name='Teste'))
        self.assertFalse((a.profile_dir()/'profiles.json').exists())
        a.run.assert_called_once()

    def test_215_upgrade_rejects_invalid_contract_before_swap(self):
        a=self.a
        root=a.stack_root()
        installed=root/a.REPOS['adaptive']
        installed.mkdir()
        (installed/'code').write_text('old')
        a.ADAPTIVE_215=a.tree_digest(installed)
        (root/'adaptive.sha').write_text(a.ADAPTIVE_215)
        src=a.HOME/'Projetos'/a.REPOS['adaptive']
        src.mkdir(parents=True)
        (src/'code').write_text('new')
        a.PINNED['adaptive']=('fixture',a.tree_digest(src))
        a.prepare_engine=Mock()
        a.adaptive_contract.side_effect=[{'validated':0},{'validated':1}]
        with self.assertRaisesRegex(a.Stop,'profile_invalid'):
            a.snapshot('adaptive')
        self.assertEqual((installed/'code').read_text(),'old')
        self.assertEqual((root/'adaptive.sha').read_text(),a.ADAPTIVE_215)
        a.snapshot('adaptive')
        self.assertEqual((installed/'code').read_text(),'new')
        self.assertEqual((root/'adaptive-2.15.saved/code').read_text(),'old')

    def test_adaptive_upgrade_keeps_prior_tree_and_refuses_edits(self):
        a=self.a
        root=a.stack_root()
        installed=root/a.REPOS['adaptive']
        installed.mkdir()
        (installed/'code').write_text('old')
        a.ADAPTIVE_212=a.tree_digest(installed)
        (root/'adaptive.sha').write_text(a.ADAPTIVE_212)
        (installed/'.venv').mkdir()
        (installed/'.venv/link').symlink_to('/usr/bin/python3')
        src=a.HOME/'Projetos'/a.REPOS['adaptive']
        src.mkdir(parents=True)
        (src/'code').write_text('new')
        a.PINNED['adaptive']=('fixture',a.tree_digest(src))
        a.prepare_engine=Mock()
        (installed/'code').write_text('local edit')
        with self.assertRaisesRegex(a.Stop,'workspace_source'):
            a.snapshot('adaptive')
        (installed/'code').write_text('old')
        a.snapshot('adaptive')
        self.assertEqual((installed/'code').read_text(),'new')
        self.assertEqual((root/'adaptive-2.12.saved/code').read_text(),'old')
        a.prepare_engine.assert_called_once()
