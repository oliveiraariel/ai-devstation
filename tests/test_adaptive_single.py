"""Exercise the bundled adaptation against an exported pinned Adaptive tree."""
import os
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import Mock


@unittest.skipUnless(os.getenv('DEVSTATION_ADAPTIVE_SOURCE'), 'requires pinned Adaptive archive')
class SingleAgent(unittest.TestCase):
    def test_dispatch(self):
        root = Path(__file__).resolve().parents[1] / 'desktop/src-tauri/src'
        app = types.ModuleType('app')
        for name in ('workspace', 'role_profiles', 'install'):
            exec((root / (name + '.py')).read_text(), app.__dict__)
        app.ADAPTIVE_PATCH = (root / 'adaptive-single.patch').read_text()
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'runtime'
            app.HOME = Path(tmp)
            app.single_source(Path(os.environ['DEVSTATION_ADAPTIVE_SOURCE']), target)
            sys.path.insert(0, str(target / 'src'))
            try:
                from infrastructure.openclaw_gateway_client import OpenClawGatewayClient, OpenClawGatewayError
            finally:
                sys.path.pop(0)
            client = object.__new__(OpenClawGatewayClient)
            client._runs = {}
            client._config = Mock(agent_timeout_seconds=60)
            client._result_store = Mock()
            client._result_store.prepare_target.return_value.project_root = Path(tmp)
            client._message_store = Mock()
            client._build_message = Mock(return_value='task')
            client._persist_run_identity = Mock()
            client._with_result_store_contract = lambda payload, target: payload
            calls = []

            def rpc(method, params):
                calls.append((method, params))
                if method == 'agent':
                    return {'runId': str(len(calls))}
                return dict(ok=True, key=params['key'], entry=dict(permissionMode=params.get('permissionMode')))

            client._rpc = rpc
            task = dict(task_id='one', orchestration_id='project', work_unit_id='ordinary',
                        configuration=dict(agent='executor', model=app.ASTRA, thinking='low', policy_constraints=[]))
            client.submit(task)
            client._submit_task(task, runtime_attempt=2)
            task.update(work_unit_id='adaptive-final-review')
            task['configuration'].update(agent='reviewer', policy_constraints=['adaptive-role:final-review'])
            client.submit(task)
            keys = [p['sessionKey'] for m, p in calls if m == 'agent']
            self.assertEqual(len(set(keys)), 3)
            self.assertTrue(all(k.startswith('agent:main:subagent:') for k in keys))
            self.assertEqual(calls[-2][1]['permissionMode'], 'read-only')
            client._rpc = Mock(return_value={'ok': True, 'key': keys[-1], 'entry': {}})
            with self.assertRaises(OpenClawGatewayError):
                client.submit(task)
            self.assertEqual(client._rpc.call_count, 1)
