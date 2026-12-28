"""Provider selection, secret minimization and billing boundaries."""
import json
from pathlib import Path
import types
import unittest
from unittest.mock import Mock


class ModelProviders(unittest.TestCase):
    def setUp(self):
        a = self.a = types.ModuleType('adapter')
        for module in ('workspace', 'model_providers', 'shortcuts', 'install'):
            exec(Path('desktop/src-tauri/src', module+'.py').read_text(), a.__dict__)
        a.own_unit = Mock(return_value=True)
        self.caps = dict(providerCapabilities=[
            dict(provider='openai', quickApiKeySetup=True, loginOptions=[dict(kind='oauth')]),
            dict(provider='anthropic', quickApiKeySetup=True)])
        self.auth = dict(providers=[
            dict(provider='anthropic', effective=dict(kind='env', detail='sensitive'),
                 env=dict(source='env: ANTHROPIC_API_KEY', value='sensitive')),
            dict(provider='local', effective=dict(kind='models.json'))],
            oauth=dict(providers=[dict(provider='openai', status='expired')],
                       profiles=[dict(provider='openai', profileId='sensitive@example.com',
                                      type='oauth', status='expired', refresh='sensitive')]))
        self.catalog = dict(models=[dict(key='openai/demo', available=True),
                                    dict(key='bad key', available=True)])
        self.dashboard = dict(tokenIncluded=False, browserUrl=(
            'http://127.0.0.1:18789/#bootstrapToken=sensitive&gatewayUrl=ws%3A%2F%2F127.0.0.1%3A18789'))
        def cli(*args, **kw):
            if args[0]=='dashboard':
                self.assertIn('--browser-only',args)
                return json.dumps(self.dashboard)
            if args[0]=='gateway':
                self.assertIn('--expect-url',args)
                return json.dumps(self.caps)
            return json.dumps(self.catalog if args[1]=='list' else {'auth':self.auth})
        a.oc = Mock(side_effect=cli)
        a.run = Mock(return_value='')

    def rows(self):
        data = self.a.provider_action('providers')
        self.assertNotIn('sensitive', json.dumps(data))
        return {r['provider']: r for r in data['providers']}

    def test_inventory_never_probes_or_exports_secrets(self):
        a = self.a
        rows = self.rows()
        self.assertEqual(rows['openai']['status'], 'expired')
        self.assertEqual(rows['openai']['methods'], ['api-key', 'oauth'])
        self.assertEqual(rows['openai']['accounts'][0]['billing'], 'unknown')
        self.assertEqual(rows['anthropic']['accounts'][0]['billing'], 'api')
        self.assertTrue(rows['local']['configured'])
        self.assertFalse(rows['moonshot']['methods'])
        self.assertEqual(a.provider_summary()['models'], [dict(key='openai/demo',available=True)])
        self.assertTrue(all('--probe' not in c.args for c in a.oc.call_args_list))
        a.run.assert_not_called()

    def test_plan_evidence_and_separate_profiles(self):
        self.caps['providers'] = [dict(provider='openai', status='ok', profiles=[
            dict(profileId='sensitive-a', type='oauth', status='ok', planLabel='Plus'),
            dict(profileId='sensitive-b', type='api_key', status='static')])]
        self.auth['oauth']['profiles'] = []
        self.auth['unusableProfiles'] = [dict(provider='openai',profileId='sensitive-b',
                                               reason='rate_limit',kind='cooldown')]
        accounts = self.rows()['openai']['accounts']
        self.assertEqual([p['billing'] for p in accounts], ['subscription','api'])
        self.assertEqual(accounts[1]['status'],'rate_limit')

    def test_offline_and_broken_catalog_keep_account_diagnostics(self):
        self.a.own_unit.return_value = False
        self.catalog.clear()
        self.assertFalse(self.a.provider_summary()['catalogReady'])
        self.assertEqual(self.rows()['openai']['status'],'expired')
        with self.assertRaisesRegex(self.a.Stop, 'workspace_gateway'):
            self.a.provider_action('provider-login:openai')

    def test_invalid_provider_never_reaches_cli(self):
        for value in ('--all','openai:other','a/b','X','wrong space',''):
            with self.assertRaisesRegex(self.a.Stop, 'selection'):
                self.a.provider_action('provider-probe:'+value)
        self.a.oc.assert_not_called()

    def test_only_graphical_methods_and_checked_loopback_handoff(self):
        a = self.a
        with self.assertRaisesRegex(a.Stop,'provider_method'):
            a.provider_action('provider-login:moonshot')
        self.assertTrue(a.provider_action('provider-login:openai'))
        self.assertNotIn('sensitive', str(a.run.call_args.args))
        self.assertIn('/settings/model-providers?connect=1&provider=openai#',a.run.call_args.kwargs['data'])
        self.assertNotIn('terminal',str(a.run.call_args))
        a.run.reset_mock()
        self.dashboard['browserUrl'] = self.dashboard['browserUrl'].replace('127.0.0.1','example.org')
        with self.assertRaisesRegex(a.Stop,'provider_browser'):
            a.provider_action('provider-login:openai')
        a.run.assert_not_called()

    def test_probe_is_scoped_and_reports_only_confirmed_models(self):
        self.auth['probes'] = dict(results=[
            dict(provider='other',model='other/test',status='ok'),
            dict(provider='openai',model='other/test',status='ok'),
            dict(provider='openai',model='openai/test',status='ok'),
            dict(provider='openai',status='rate_limit',error='503 service unavailable'),
            *[dict(provider='openai',status=s,error='sensitive') for s in
              ('auth','timeout','billing','rate_limit','no_model','unexpected')]])
        data = self.a.provider_action('provider-probe:openai')
        self.assertNotIn('sensitive',json.dumps(data))
        self.assertEqual([x['status'] for x in data['results']],
                         ['unknown','ok','unavailable','auth','timeout','billing','rate_limit','no_model','unknown'])
        args=self.a.oc.call_args.args
        self.assertIn('--probe',args)
        self.assertEqual(args[args.index('--probe-provider')+1],'openai')

    def test_missing_report_is_not_success(self):
        with self.assertRaisesRegex(self.a.Stop,'provider_probe'):
            self.a.provider_action('provider-probe:openai')
        self.auth.clear()
        with self.assertRaisesRegex(self.a.Stop,'provider_status'):
            self.a.provider_summary()

    def test_native_claude_subscription_and_secret_minimization(self):
        for kind,billing in [('subscription','subscription'),('api','api'),('native','unknown')]:
            self.caps['providers']=[dict(provider='claude-cli',status='ok',profiles=[],
                                          nativeAuth=dict(kind=kind,plan='Pro',email='sensitive'))]
            account,=self.rows()['claude-cli']['accounts']
            self.assertEqual(account['billing'],billing)
            self.assertNotIn('sensitive',json.dumps(account))
