"""Exercise every catalog route without mutating the workstation."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import ModuleType
from unittest import TestCase
from unittest.mock import Mock


class BetaCatalog(TestCase):
    def setUp(self):
        a = self.a = ModuleType('catalog')
        for part in ('sources', 'oracle_upgrade', 'install'):
            exec(Path('desktop/src-tauri/src', part+'.py').read_text(), vars(a))
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        a.HOME = a.DATA = a.BIN = a.NODE = Path(temp.name)
        a.scan_cmd = Mock(return_value='')
        a.run = Mock(return_value=None)
        a.read_receipt = Mock(return_value=None)
        a.running_oracle = Mock(return_value=False)
        a.installed = Mock(return_value={})
        a.apt_selection = Mock(return_value=([], a.AptChanges(), {}))
        a.guide_presence = Mock(return_value=(False, None))
        a.ora_plan = Mock(side_effect=a.Stop('unavailable'))

    def test_full_inventory_and_operation_boundaries(self):
        a = self.a
        ids = set(a.ROUTES)
        self.assertEqual(len(ids), 145)
        self.assertEqual(ids, set(a.endpoints()) | set(a.APT) | {a.HR})
        rows = a.merge_catalog([])
        self.assertEqual(set(r['id'] for r in rows), ids)
        self.assertEqual(len(rows), 145)
        for key in ids:
            with self.subTest(tool=key):
                r = a.preview([key])['rows'][0]
                self.assertEqual(r['id'], key)
                self.assertEqual(r['route'], a.ROUTES[key])
                if key in a.GUIDE or key == 'MySQL Workbench':
                    self.assertEqual(r['state'], 'guide')
                    self.assertTrue(r['url'].startswith('https://'))
                self.assertEqual(a.allowed_actions(dict(id=key,presence='Unknown')), [])
                self.assertEqual(a.allowed_actions(dict(id=key,presence='AbsentInScope')), ['install'])
                with self.assertRaises(a.Stop):
                    a.inspect_removal(key, None, False)
                for action in ('update', 'reinstall'):
                    plan = a.maintenance_plan([key], action, None)
                    self.assertEqual(plan['rows'][0]['state'], 'blocked')
                    self.assertFalse(plan['packages'])

    def test_installed_apt_inventory(self):
        a = self.a
        data = ''.join(p+' ii 2.0.0\n' for p in a.packages(a.APT))
        a.scan_cmd.side_effect = lambda cmd,*args: data if cmd.endswith('dpkg-query') else ''
        rows = {r['id']:r for r in a.merge_catalog([])}
        for key in a.APT:
            with self.subTest(tool=key):
                self.assertEqual(rows[key]['presence'], 'Present')
                self.assertIn('reinstall', rows[key]['actions'])
                self.assertEqual('remove' in rows[key]['actions'], key not in a.PROTECTED)

    def test_source_and_receipt_formats(self):
        a = self.a
        self.assertEqual(a.tool_release('uv 0.7.2 (build)'), '0.7.2')
        self.assertEqual(a.tool_release('v22.1.3'), '22.1.3')
        self.assertIsNone(a.tool_release('22.1.3-beta'))
        self.assertEqual(a.parse_source('workbench','mysql-workbench-community-8.0.41-1.deb'), '8.0.41')
        self.assertIsNone(a.parse_source('workbench','mysql-server-8.4.3.deb'))

    def test_missing_apt_and_private_repo(self):
        a = self.a
        for key in ('Helm','kubectl','Valkey'):
            a.apt_selection.return_value = ([],a.AptChanges(),{a.APT[key]:'apt_resolution'})
            self.assertEqual(a.preview([key])['rows'][0]['url'],a.FALLBACK[key])
        self.assertEqual(a.preview(['control-room'])['rows'][0]['reason'],'repo_access')

    def test_failure_isolated(self):
        a = self.a
        a.installed.return_value = {'curl':'1.0','wget':'1.0'}
        def simulate(args, reinstall):
            if 'curl=1.0' in args:
                raise a.Stop('apt_resolution')
            return [], []
        a.apt_maintenance = simulate
        plan = a.maintenance_plan(['curl','wget'],'reinstall',None)
        self.assertEqual(plan['packages'], ['wget=1.0'])
        self.assertEqual([r['state'] for r in plan['rows']], ['blocked','pending'])
