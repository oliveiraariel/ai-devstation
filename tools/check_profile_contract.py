"""Offline cross-repository test. Pass the pinned Adaptive checkout as argument."""
import json
from pathlib import Path
import shutil
import sys
import venv
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
import test_role_profiles

source = Path(sys.argv.pop(1)).resolve() / "src"


class Contract(test_role_profiles.Profiles):
    def test_installed_protocol(self):
        a = self.a
        a.adaptive_contract = self.contract
        root = a.stack_root() / a.REPOS['adaptive']
        venv.create(root / '.venv', with_pip=False, symlinks=True)
        site = next((root / '.venv/lib').glob('python*/site-packages'))
        for package in ('adaptive_orchestrator', 'application', 'domain', 'infrastructure'):
            shutil.copytree(source / package, site / package, ignore=shutil.ignore_patterns('__pycache__'))
        caps = self.act('list')['capabilities']
        self.assertEqual(caps['groups']['executor'], ['worker1','worker2','worker3'])
        item = dict(a.profile_suggested(), name='Teste')
        item['routes']['worker2']['model'] = 'other/code'
        key = self.act('save', profile=item)['selected']
        before = (a.profile_dir()/'profiles.json').read_bytes()
        changes = a.adaptive_contract('project', profile=item)
        self.assertNotIn('model', changes['executor'])
        self.assertEqual(a.adaptive_contract('resolve', profile=item, changes=changes), item)
        inherited = a.adaptive_contract('resolve', profile=item,
            changes={'orchestrator':{'thinking':'$session'}}, session={'thinking':'high'})
        self.assertEqual(inherited['routes']['planner']['thinking'], 'high')
        self.assertEqual(json.loads(before)[key], item)
        self.assertEqual((a.profile_dir()/'profiles.json').read_bytes(), before)
        self.assertEqual(self.config.read_bytes(), self.original)


if __name__ == '__main__':
    unittest.main(defaultTest='Contract.test_installed_protocol')
