"""No provider, Gateway or account needed."""
import json
from pathlib import Path
import types
import unittest
from unittest.mock import Mock


class Diagnostics(unittest.TestCase):
    def setUp(self):
        self.a=a=types.ModuleType('adapter')
        for name in ('workspace','role_profiles','install'):
            exec(Path('desktop/src-tauri/src',name+'.py').read_text(),a.__dict__)
        self.config=a.profile_default()
        a.gateway_live=Mock(return_value=True)
        a.adaptive_contract=Mock(return_value=dict(stamp='current',active='lab',profiles={'lab':self.config}))
        a.diagnostic_agents=Mock(return_value={'main':a.ASTRA,'executor':a.ASTRA,'reviewer':a.ASTRA})
        a.profile_catalog=Mock(return_value={a.ASTRA:['low','medium']})
        self.request=dict(role='planner',authorized=True,stamp='current',native=a.ASTRA,thinking='low')
        a.oc=Mock()

    def test_catalog_check_sends_no_agent_request(self):
        a=self.a
        self.config['routes']['worker3']['model']='other/test'
        result=a.diagnostic_routes()
        self.assertEqual(len(result['routes']),7)
        self.assertFalse(result['routes'][3]['available'])
        self.assertEqual(a.profile_catalog.call_count,1)
        self.assertEqual({r['agent'] for r in result['routes']},{'main'})
        a.oc.assert_not_called()

    def test_block_invalid_or_stale_authorization(self):
        a=self.a
        for change in ({'authorized':1},{'role':'chat'},{'stamp':'old'},
                       {'native':'other/test'},{'thinking':'high'}):
            with self.assertRaises(a.Stop):
                a.diagnostic_probe({**self.request,**change})
        a.profile_catalog.return_value={}
        with self.assertRaisesRegex(a.Stop,'profile_model'):
            a.diagnostic_probe(self.request)
        a.oc.assert_not_called()

    def test_receipt_not_prompt_or_request_shaping(self):
        a=self.a
        def gateway(*args,**kw):
            params=json.loads(args[args.index('--params')+1])
            self.assertTrue(params['modelRun'])
            self.assertEqual(params['promptMode'],'none')
            self.assertFalse(params['deliver'])
            self.assertNotIn('sessionKey',params)
            self.assertNotIn('provider',params)
            key=params['idempotencyKey']
            receipt=dict(runId=key,requested=dict(provider='example',model='a'),
                         effective=dict(provider='example',model='b'),rerouted=True)
            return json.dumps(dict(status='ok',runId=key,result=dict(payloads=['private'],
                meta=dict(requestShaping=dict(thinking='low'),agentMeta=dict(terminalReceipt=receipt)))))
        a.oc.side_effect=gateway
        self.assertEqual(a.diagnostic_probe(self.request),
                         dict(completed=True,requested='example/a',effective='example/b',rerouted=True))
        a.oc.assert_called_once()

    def test_no_retry_on_uncertain_result(self):
        a=self.a
        a.oc.return_value='{"status":"ok","runId":"wrong"}'
        self.assertEqual(a.diagnostic_probe(self.request),dict(completed=False))
        a.oc.assert_called_once()
