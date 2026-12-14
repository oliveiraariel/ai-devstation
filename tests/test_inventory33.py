"""Read-only inventory and APT planning regressions."""
import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from test_batch import module


class Inventory(TestCase):
    def setUp(self):
        a=self.a=module('desktop/src-tauri/src/install.py')
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        a.HOME=Path(temp.name)
        a.DATA=a.HOME/'.local/share/ai-devstation'
        a.NODE=a.DATA/'node'

    def scan(self,raw='sqlite3 ii 3.45.1-1\npython3-venv ii 3.12.3-1'):
        def cmd(*args):
            if 'dpkg-query' in args[0]:
                return raw
            if 'apt-cache' in args[0]:
                return 'sqlite3:\n  Installed: 3.45.1-1\n  Candidate: 3.45.1-2'
            if 'flatpak' in args[0]:
                return 'com.google.Chrome\t'+('121.0.0' if 'list' in args else '122.0.0')
            if 'dpkg' in args[0]:
                return ''
        with patch.object(self.a,'scan_cmd',side_effect=cmd):
            return {r['id']:r for r in self.a.merge_catalog([])}

    def test_system_and_flatpak(self):
        rows=self.scan()
        self.assertEqual(len(rows),145)
        self.assertEqual(rows['SQLite']['freshness'],'Outdated')
        self.assertEqual(rows['SQLite']['candidate'],'3.45.1-2')
        self.assertEqual(rows['venv']['presence'],'Present')
        self.assertEqual(rows['Podman']['presence'],'AbsentInScope')
        self.assertEqual(rows['Google Chrome']['version'],'121.0.0')
        self.assertEqual(rows['Google Chrome']['candidate'],'122.0.0')

    def test_source_failure_is_not_absence(self):
        self.assertEqual(self.scan(None)['SQLite']['presence'],'Unknown')

    def test_read_only_project(self):
        p=self.a.HOME/'DevStation-Projeto-test/node_modules/react'
        p.mkdir(parents=True)
        (p/'package.json').write_text('{"name":"react","version":"19.1.0"}')
        self.assertEqual(self.scan()['React']['version'],'19.1.0')
        self.assertFalse(self.a.DATA.exists())

    def test_dependency_upgrade(self):
        a=self.a
        report='Inst libsqlite3-0 [3.45.1-1] (3.46.1-7+deb13u2 Debian:13/stable [amd64])\nInst sqlite3 (3.46.1-7+deb13u2 Debian:13/stable [amd64])'
        with patch.object(a,'run',side_effect=[report,'']):
            changes=a.apt_plan(['sqlite3'])
        self.assertEqual(len(changes.updates),1)
        self.assertIn('sqlite3=3.46.1-7+deb13u2',changes)

    def test_no_downgrade(self):
        a=self.a
        report='Inst libsqlite3-0 [4] (3 repo)\nInst sqlite3 (3 repo)'
        with patch.object(a,'run',side_effect=[report,None]):
            self.assertIsNone(a.apt_plan(['sqlite3']))

    def test_independent_packages(self):
        a=self.a
        def resolve(*args,**kwargs):
            self.assertEqual(args[0],'/usr/bin/apt-get')
            if 'podman' in args:
                return None
            return '\n'.join(f'Inst {k} (1 repo)' for k in args[args.index('install')+1:])
        with patch.object(a.os,'access',return_value=True),patch.object(a,'installed',return_value={}),patch.object(a,'run',side_effect=resolve):
            plan=a.preview(['venv','Podman','SQLite','git'])
        self.assertEqual(plan['packages'],['git','python3-venv','sqlite3'])
        self.assertEqual(plan['rows'][1]['reason'],'apt_resolution')
        self.assertEqual([r['state'] for r in plan['rows']],['pending','blocked','pending','pending'])

    def test_no_pkexec(self):
        a=self.a
        with patch.object(a.os,'access',return_value=False),patch.object(a,'installed',return_value={}):
            self.assertEqual(a.preview(['SQLite'])['rows'][0]['reason'],'auth_missing')
