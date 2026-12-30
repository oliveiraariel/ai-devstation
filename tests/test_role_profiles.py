"""Exercise the same unprivileged interpreter as the desktop, with isolated services."""
import json
import os
import venv
from pathlib import Path
import shutil
import tempfile
import types
import unittest
from unittest.mock import Mock


def legacy_profile(a):
    # An explicit activation writes a normal routes-v1 revision. Keep the legacy
    # factory entry unchanged so existing agents can be verified and restored.
    item = a.profile_default()
    item['name'] = 'Equilíbrio 2.14'
    for role, row in item['routes'].items():
        if role == 'chat' or role.startswith('worker'):
            row.update(model='openai/gpt-6.1-sol', thinking='low')
        elif role == 'planner':
            row['thinking'] = 'medium'
    return item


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
        a.adaptive_contract=Mock(return_value={'validated':1})
        if os.environ.get("ADAPTIVE_TEST_SOURCE") and "upgrade" not in self._testMethodName:
            self.install_contract(Path(os.environ["ADAPTIVE_TEST_SOURCE"])/"src")
        self.item=a.profile_default()
        self.item['name']='Estudos'
        self.item['routes']['chat']=dict(model='other/code',thinking='high')

    def install_contract(self, source):
        a=self.a
        root=a.stack_root()/a.REPOS["adaptive"]
        venv.create(root/".venv",with_pip=False,symlinks=True)
        site=next((root/".venv/lib").glob("python*/site-packages"))
        for package in ("adaptive_orchestrator","application","domain","infrastructure"):
            shutil.copytree(source/package,site/package,ignore=shutil.ignore_patterns("__pycache__"))
        a.adaptive_contract=self.contract

    def catalog_fixture(self, op, **data):
        # Standalone transport double. ADAPTIVE_TEST_SOURCE runs the same tests
        # with the real pinned CLI in a temporary venv instead.
        import hashlib
        a=self.a
        root=a.profile_dir()
        root.mkdir(parents=True,exist_ok=True)
        store=a.profile_store()
        profiles={'equilibrio':a.profile_default(),**store}
        active=a.active_profile()
        if op=='capabilities':
            return {}
        if op=='list':
            return dict(active=active, profiles=profiles, stamp=json.dumps(profiles))
        key=data.get('id')
        if data['stamp']!=json.dumps(profiles):
            return {'conflict':True}
        def write(path,raw):
            path.write_bytes(raw)
            path.chmod(0o600)
        if op=='activate':
            if profiles[key]!=data['profile']:
                raise a.Stop('profile_invalid')
            revision=key
            if key!='equilibrio':
                raw=a.profile_bytes(key,profiles[key])
                revision=hashlib.sha256(raw).hexdigest()
                write(root/(revision+'.json'),raw)
            write(root/'active',revision.encode())
            return self.catalog_fixture('list')
        if key==active:
            return {'conflict':True}
        if op=='save':
            key=key or a.secrets.token_hex(16)
            store[key]=a.profile_validate(data['profile'])
        else:
            del store[key]
        write(root/'profiles.json',json.dumps(store).encode())
        return dict(self.catalog_fixture('list'),selected=key)

    def act(self,op,**data):
        if self.a.adaptive_contract is not self.contract:
            self.a.adaptive_contract=self.catalog_fixture
            self.contract=self.a.adaptive_contract
        if op!="list" and "stamp" not in data:
            data["stamp"]=self.contract("list")["stamp"]
        return self.a.profile_action(dict(op=op,data=data))

    def save(self):
        return self.act('save',profile=self.item)['selected']

    def activate(self,key):
        return self.act('activate',id=key,profile=self.item,authorized=True)

    def test_equilibrio_214_needs_consent_and_catalog_before_activation(self):
        a = self.a
        item = legacy_profile(a)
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
        self.policy.write_text('Custom policy')
        self.item = legacy_profile(a)
        self.activate(self.save())
        agents = json.loads(self.config.read_text())['agents']
        routes = json.loads((a.profile_dir()/(a.profile_revision()+'.json')).read_text())['routes']
        for role in ('chat','worker1','worker2','worker3'):
            self.assertEqual(routes[role],dict(model='openai/gpt-6.1-sol',thinking='low'))
        for role in ('planner','reviewer','specialist','direct'):
            self.assertEqual(routes[role],dict(model=a.ASTRA,thinking='medium'))
        self.assertEqual(self.config.read_bytes(), self.original)
        self.assertEqual(self.policy.read_text(),'Custom policy')

    def test_agent_catalogs_match_readiness_and_activation(self):
        a=self.a
        a.legacy_team=lambda:True
        catalogs={'main':{a.ASTRA:['medium','low']},
                  'executor':{'other/code':['high']},'reviewer':{a.ASTRA:['medium']}}
        a.profile_catalog=Mock(side_effect=lambda agent,attempts:catalogs[agent])
        state=self.act('list')
        self.assertEqual(state['agentModels'],catalogs)
        self.assertEqual(state['roleAgents']['worker3'],'executor')
        self.assertFalse(a.profile_ready())
        for role in ('worker1','worker2','worker3','specialist'):
            self.item['routes'][role]=dict(model='other/code',thinking='high')
        key=self.save()
        self.activate(key)
        self.assertTrue(a.profile_ready())
        catalogs['reviewer'][a.ASTRA]=['low']
        self.assertFalse(a.profile_ready())
        with self.assertRaisesRegex(a.Stop,'profile_model'):
            self.activate(key)

    def test_missing_catalog_does_not_borrow_main(self):
        a=self.a
        a.legacy_team=lambda:True
        a.profile_catalog=Mock(side_effect=[{a.ASTRA:['low']},a.Stop('profile_model'),{'other/code':['high']}])
        state=self.act('list')
        self.assertEqual(state['agentModels']['executor'],{})
        self.assertIn('other/code',state['agentModels']['reviewer'])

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
        self.assertEqual(set(settings['entries']),{'main'})
        self.assertEqual(set(a.probe_agents().values()),{'main'})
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

    def test_selection_never_restarts_gateway(self):
        a=self.a
        a.bridge_live.return_value=False
        self.activate(self.save())
        a.gateway_start.assert_not_called()
        a.gateway_stop.assert_not_called()
        a.gateway_rpc.assert_not_called()
        self.assertEqual(self.config.read_bytes(),self.original)

    def test_external_change_conflicts(self):
        stamp=self.act('list')['stamp']
        key=self.contract('save',profile=self.item,stamp=stamp)['selected']
        self.assertIn(key,self.act('list')['profiles'])
        with self.assertRaisesRegex(self.a.Stop,'profile_locked'):
            self.act('delete',id=key,stamp=stamp)
        self.assertIn(key,self.contract('list')['profiles'])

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
            a.adaptive_validate_profiles({'a':self.item})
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
