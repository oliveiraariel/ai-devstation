import json
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import Mock


class Projects(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        a=self.a=types.ModuleType('adapter')
        for name in ('workspace','model_providers','role_profiles','shortcuts','install'):
            exec(Path('desktop/src-tauri/src',name+'.py').read_text(),a.__dict__)
        a.HOME=Path(tmp.name).resolve()
        a.gateway_live=a.managed_equilibrium=lambda:True
        a.launch=Mock()
        a.oc=Mock()
        self.root=str(a.HOME/'Projetos'/'Demo (A)')
        self.key='agent:main:dashboard:12345678-1234-1234-1234-123456789abc'
        a.project_action('project-create:Demo (A)')

    def test_catalog(self):
        a=self.a
        base=a.HOME/'Projetos'
        (base/'adaptive-ai-orchestrator').mkdir()
        (base/'link').symlink_to(a.HOME)
        self.assertEqual(a.project_action('projects')['names'],['Demo (A)'])
        for name in ['../a','/tmp','Demo (A)','.git','link','ariel-agent-skills','a\n']:
            with self.assertRaises(a.Stop):
                a.project_action('project-create:'+name)
        with self.assertRaises(a.Stop):
            a.project_action('project-new:link')
        a.oc.assert_not_called()

    def test_create_without_turn(self):
        a=self.a
        a.oc.return_value=json.dumps(dict(ok=True,runStarted=False,key=self.key,entry=dict(sessionRoot=self.root)))
        self.assertEqual(a.project_action('project-new:Demo (A)'),dict(opened=True))
        args=a.oc.call_args.args
        self.assertIn('ws://127.0.0.1:18789',args)
        self.assertEqual(json.loads(args[args.index('--params')+1]),dict(agentId='main',cwd=self.root))
        a.launch.assert_called_once_with(['/usr/bin/xdg-open','http://127.0.0.1:18789/chat/main/dashboard/'+self.key.split(':')[-1]])

    def test_wrong_root_or_key(self):
        a=self.a
        for root,key in [(self.root+'X',self.key),(self.root,self.key+'?token=x')]:
            a.oc.return_value=json.dumps(dict(ok=True,runStarted=False,key=key,entry=dict(sessionRoot=root)))
            with self.assertRaises(a.Stop):
                a.project_action('project-new:Demo (A)')
        a.launch.assert_not_called()

    def test_resume_only_selected_main(self):
        a=self.a
        row=dict(spawnedCwd=self.root,workspaceDir=self.root,key=self.key,updatedAt=3)
        other=[dict(row,key=self.key.replace('main','executor')),dict(row,workspaceDir='/tmp'),dict(row,archived=True)]
        a.oc.return_value=json.dumps(dict(sessions=other))
        self.assertEqual(a.project_action('project-resume:Demo (A)'),dict(missing=True))
        a.launch.assert_not_called()
        a.oc.return_value=json.dumps(dict(sessions=other+[dict(row,updatedAt=1,key=self.key[:-1]+'d'),row]))
        a.project_action('project-resume:Demo (A)')
        self.assertTrue(a.launch.call_args.args[0][1].endswith('abc'))
        self.assertTrue(all(c.args[2]=='sessions.list' for c in a.oc.call_args_list))

    def test_agent_layout_is_read_only_and_distinct_from_personal_folders(self):
        a=self.a
        base=a.HOME/'.openclaw'
        (base/'workspace').mkdir(parents=True)
        (base/'workspace-executor').symlink_to(a.HOME)
        data=a.project_action('project-create:workspace')
        self.assertEqual(data['names'],['Demo (A)','workspace'])
        self.assertEqual({row['role']:row['present'] for row in data['agents']},
                         {'main':True,'reviewer':False,'executor':False})
        self.assertFalse((base/'workspace-reviewer').exists())
        self.assertNotIn(str(a.HOME),json.dumps(data))
        self.assertEqual(a.project_action('projects'),data)
        a.oc.assert_not_called()

    def test_remote_no_local_checkout_or_shell_interpolation(self):
        a=self.a
        job='b'*32
        before=set(a.HOME.rglob('*'))
        req=dict(billing='subscription',repo='owner/demo',sha='a'*40,objective='Verificar "exemplo" $(pwd)')
        a.run=Mock(return_value=json.dumps(dict(job=job,state='queued',token='secret')))
        self.assertEqual(a.remote_project(json.dumps(req)),dict(job=job,state='queued'))
        args=a.run.call_args
        self.assertIn('-oStrictHostKeyChecking=yes',args.args)
        self.assertIn('-oForwardAgent=no',args.args)
        self.assertEqual(json.loads(args.kwargs['data']),req)
        self.assertNotIn(req['objective'],str(args.args))
        self.assertEqual(set(a.HOME.rglob('*')),before)

    def test_remote_untrusted_inputs_and_response(self):
        a=self.a
        a.run=Mock(return_value=json.dumps(dict(job='b'*32,state='COMPLETED')))
        for data in [dict(job='../x'),dict(job='a'*32,host='elsewhere'),
                     dict(repo='owner/demo',sha='main',objective='test')]:
            with self.assertRaises(a.Stop):
                a.remote_project(json.dumps(data))
        a.run.assert_not_called()
        with self.assertRaises(a.Stop):
            a.remote_project(json.dumps(dict(job='a'*32)))

    def test_subscription_check_has_no_objective_and_no_secret_output(self):
        a=self.a
        a.run=Mock(return_value=json.dumps(dict(state="chatgpt",email="secret")))
        payload='{"check":"subscription"}'
        self.assertEqual(a.remote_project(payload),dict(state='chatgpt'))
        self.assertEqual(json.loads(a.run.call_args.kwargs["data"]),json.loads(payload))
        with self.assertRaises(a.Stop):
            a.remote_project(json.dumps(dict(repo='owner/demo',sha='b'*40,objective='test')))
        a.run.assert_called_once()

    def vps_fixture(self):
        import base64
        a=self.a
        key=a.HOME/'.ssh'/'id_dev'
        key.parent.mkdir()
        key.touch(mode=0o600)
        public=base64.b64encode(b'\0\0\0\x0bssh-ed25519\0\0\0\x20'+b'x'*32).decode()
        cfg=dict(host='vps.example',port='22',user='dev',identity=key.name,publicKey='ssh-ed25519 '+public)
        checks=dict.fromkeys(['tools','service','repositories','gateway','linger'],True)
        a.run=Mock(return_value=json.dumps(dict(protocol=11,checks=checks)))
        return cfg,checks

    def test_vps_activation_is_private_and_rechecks(self):
        a=self.a
        config,checks=self.vps_fixture()
        before=a.vps_settings(dict(vps='read'))
        self.assertEqual(a.vps_settings(dict(vps='test',config=config)),dict(checks=checks))
        self.assertEqual(a.vps_settings(dict(vps='read')),before)
        saved=a.vps_settings(dict(vps='activate',config=config))
        self.assertEqual(a.run.call_count,2)
        self.assertEqual(saved['config'],config)
        self.assertEqual((a.HOME/'.config/devstation/vps.json').stat().st_mode&0o777,0o600)
        with self.assertRaises(a.Stop):
            a.remote_project(json.dumps(dict(job='a'*32,target=before['target'])))
        a.vps_settings(dict(vps='off'))
        with self.assertRaises(a.Stop):
            a.remote_project(json.dumps(dict(job='a'*32,target=saved['target'])))
        self.assertEqual(a.run.call_count,2)
        self.assertEqual(a.vps_settings(dict(vps='alias')),before)

    def test_incomplete_vps_never_activates(self):
        a=self.a
        config,checks=self.vps_fixture()
        checks['linger']=False
        a.run.return_value=json.dumps(dict(protocol=11,checks=checks,secret="private"))
        self.assertEqual(a.vps_settings(dict(vps='activate',config=config)),dict(checks=checks))
        self.assertEqual(a.vps_read(),dict(mode='alias'))

    def test_vps_bad_input_and_links_rejected(self):
        a=self.a
        config,_=self.vps_fixture()
        for change in [dict(host='-oProxyCommand'),dict(user='root'),dict(port='65536'),
                       dict(identity='../file'),dict(publicKey='private')]:
            with self.assertRaises(a.Stop):
                a.vps_settings(dict(vps='test',config={**config,**change}))
        (a.HOME/'.ssh/link').symlink_to(a.HOME/'.ssh/id_dev')
        with self.assertRaises(a.Stop):
            a.vps_settings(dict(vps='test',config=dict(config,identity='link')))
        a.run.assert_not_called()
