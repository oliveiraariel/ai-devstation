"""Run from the repository root with Adaptive's src on PYTHONPATH. No network."""
import os
from pathlib import Path
import sys
from unittest.mock import Mock, patch
import unittest

from application.execution_profiles import select_new_project_profile, ExecutionProfile
from domain.resource_configuration import ResourceConfiguration
from domain.task_package import TaskPackage
from infrastructure.openclaw_adapter import OpenClawAdapter

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
import test_role_profiles


class Integration(test_role_profiles.Profiles):
    def test_dispatch(self):
        self.check_dispatch(False)

    def test_customized_dispatch(self):
        self.check_dispatch(True)

    def check_dispatch(self, customize):
        a = self.a
        a.provider_json.return_value['models'].append(dict(
            provider='openai', id='gpt-6.1-sol', available=True, thinkingLevels=[dict(id='low')]))
        if a.adaptive_contract is not self.contract:
            import application.role_routes
            self.install_contract(Path(application.role_routes.__file__).resolve().parents[1])
        self.item = test_role_profiles.legacy_profile(a)
        if customize:
            self.item['routes']['worker2'] = dict(model='other/code', thinking='high')
            self.item['routes']['planner']['thinking'] = 'low'
        self.activate(self.save())
        with patch.dict(os.environ, {'HOME': str(a.HOME),
                                     'ADAPTIVE_MODEL_ROUTING_LOG': str(a.HOME / 'audit')}):
            profile = select_new_project_profile(
                'equilibrio', policy_path=a.HOME/'policy', override_authorized=True,
                override_actor='test', override_reason='integration')
            self.assertEqual(profile.route_revision, a.profile_revision())
            client = Mock()
            client.submit.side_effect = ['plan', 'one', 'two', 'three']
            for planning, count, agent in [(True, 1, 'main'), (False, 3, 'executor')]:
                adapter = OpenClawAdapter(client, equilibrio=True,
                    route_revision=profile.route_revision, planner=planning)
                for i in range(count):
                    key = agent + str(i)
                    adapter.submit(TaskPackage(task_id=key, work_unit_id=key, objective='Test',
                        orchestration_id='integration', expected_output=('OK',),
                        acceptance_criteria=('OK',), configuration=ResourceConfiguration(agent=agent)))
                    config = client.submit.call_args.args[0]['configuration']
                    role = 'planner' if planning else 'worker'+str(i+1)
                    for field in ('model', 'thinking'):
                        self.assertEqual(config[field], self.item['routes'][role][field])
            snapshot = profile.to_dict()
            self.act('activate', id='equilibrio', profile=a.profile_default())
            self.assertEqual(ExecutionProfile.from_dict(snapshot), profile)


if __name__ == '__main__':
    unittest.main(defaultTest=['Integration.test_dispatch', 'Integration.test_customized_dispatch'])
