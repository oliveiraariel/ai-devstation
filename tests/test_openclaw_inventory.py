"""OpenClaw inventory, reviewed maintenance and real profile file lifecycle."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from test_batch import module


class OpenClawInventory(unittest.TestCase):
    def setUp(self):
        self.a = a = module('desktop/src-tauri/src/install.py')
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        a.HOME = Path(home.name)
        a.DATA = a.HOME/'.local/share/ai-devstation'
        a.BIN = a.HOME/'.local/bin'
        a.BIN.mkdir(parents=True)
        self.con = a.db()
        self.addCleanup(self.con.close)
        self.root = a.HOME/'.local/lib/node_modules/openclaw'
        self.root.mkdir(parents=True)
        self.link = a.BIN/'openclaw'
        cli = self.root/'openclaw.mjs'
        cli.write_text('#!/usr/bin/env node\n')
        cli.chmod(0o755)
        self.link.symlink_to(cli)
        self.record(a.OPENCLAW_TARGET)

    def record(self, version):
        (self.root/'package.json').write_text(json.dumps(dict(name='openclaw', version=version)))
        self.a.track(self.con, 'openclaw', 'agents', self.a.receipt('openclaw'))

    def scan(self, base=None):
        with patch.object(self.a, 'scan_cmd', return_value=''):
            return next(r for r in self.a.merge_catalog(base or []) if r['id']=='openclaw')

    def plan(self, action='update'):
        return self.a.maintenance_plan(['openclaw'], action, self.con)['rows'][0]

    def test_target_beats_public_latest(self):
        row = self.scan([dict(id='openclaw', presence='Present', source='DevStation',
                              copies=1, version=self.a.OPENCLAW_TARGET, candidate='2026.12.24')])
        self.assertEqual(row['candidate'], self.a.OPENCLAW_TARGET)
        self.assertNotIn('update', row['actions'])
        self.assertEqual(self.plan()['reason'], 'current')

    def test_older_and_newer(self):
        self.record('2026.12.8')
        self.assertIn('update', self.scan()['actions'])
        self.assertEqual(self.plan()['target'], self.a.OPENCLAW_TARGET)
        self.record('2099.1.1')
        self.assertEqual(self.scan()['actions'], ['remove'])
        for action in ['update', 'reinstall']:
            self.assertEqual(self.plan(action)['state'], 'blocked')

    def test_missing_or_broken_launcher(self):
        stale = self.scan()
        self.link.unlink()
        for broken in (False, True):
            if broken:
                self.link.symlink_to(self.root/'missing')
            row = self.scan([stale.copy()])
            self.assertEqual(row['presence'], 'Unknown')
            self.assertEqual(row['actions'], [])

    def test_shared_then_archived(self):
        a = self.a
        a.track(self.con, 'openclaw', 'second')
        self.assertEqual(self.scan()['owners'], ['agents', 'second'])
        for profile, expected in [('agents','Present'), ('second','AbsentInScope')]:
            req = dict(ids=['openclaw'], profile=profile, dependencies={})
            plan = a.removal(req, lambda _: None)
            a.removal(dict(req, revision=plan['revision']), lambda _: None)
            self.assertEqual(self.scan()['presence'], expected)
            self.assertNotIn(profile, self.scan()['owners'])
        self.assertEqual(self.scan()['actions'], ['install'])
        self.assertTrue(list((a.DATA/'preservados').glob('*/*-openclaw/package.json')))

    def test_external_copy_is_preserved(self):
        with self.con:
            self.con.execute("DELETE FROM receipts")
        self.assertEqual(self.scan()['actions'], [])
        req = dict(ids=['openclaw'], profile='agents', dependencies={})
        plan = self.a.removal(req, lambda _: None)
        self.a.removal(dict(req, revision=plan['revision']), lambda _: None)
        self.assertTrue(self.link.is_file())
        self.assertEqual(self.scan()['presence'], 'Present')

    def test_upgrade_uses_reviewed_target(self):
        self.record('2026.12.8')
        a = self.a
        req = dict(ids=['openclaw'], action='update')
        plan = a.maintenance(req, self.fail)
        original = a.run
        calls = []
        def npm(cmd, *args, **kwargs):
            if cmd == 'npm':
                calls.append(args[-1])
                self.root.mkdir()
                cli = self.root/'openclaw.mjs'
                cli.touch(mode=0o755)
                self.link.symlink_to(cli)
                (self.root/'package.json').write_text(json.dumps(dict(name='openclaw', version=a.OPENCLAW_TARGET)))
                return ''
            if cmd == self.link:
                return a.OPENCLAW_TARGET
            return original(cmd, *args, **kwargs)
        with patch.object(a, 'run', side_effect=npm), patch.object(a.shutil, 'which', return_value=None):
            result = a.maintenance(dict(req, revision=plan['revision']), lambda _: None)
        self.assertEqual(calls, ['openclaw@'+a.OPENCLAW_TARGET])
        self.assertEqual(result['rows'][0]['state'], 'done')
        self.assertNotIn('update', self.scan()['actions'])
