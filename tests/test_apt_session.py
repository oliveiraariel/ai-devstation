"""Exercise the packaged helper as a normal user, with a private APT root."""
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


class AptSession(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        subprocess.run([sys.executable, 'packaging/build-apt.py', tmp.name], check=True)
        self.helper = self.base/'apt-session'
        self.mod = runpy.run_path(str(self.helper))

    def test_scoped_pins_only(self):
        m=self.mod
        catalog=json.loads((self.base/'apt-catalog.json').read_text())
        action,allowed=m['selected'](dict(ids=['git','venv'],action='install'),catalog)
        self.assertIn('git',allowed)
        self.assertNotIn('curl',allowed)
        for pins in [['curl=1'],['git'],['git=1','git=1'],['git=/tmp/file'],['-o=1'],['git=1\n']]:
            with self.assertRaises(m['Stop']):
                m['command'](dict(pins=pins),action,allowed)

    def test_changed_plan_refused(self):
        m=self.mod
        preview=subprocess.CompletedProcess([],0,b'Inst git (1 example)\nInst curl (2 example)\n')
        with patch.object(subprocess,'run',return_value=preview):
            with self.assertRaises(m['Stop']):
                m['command'](dict(pins=['git=1'],changes=['git=1']),'update',{'git'})

    @unittest.skipUnless(all(shutil.which(n) for n in ['dpkg-deb','dpkg-scanpackages']) and
                         Path('/usr/bin/apt-get').exists() and os.geteuid()!=0,'requires non-root Debian tools')
    def test_one_process_refresh_apply_and_exit(self):
        t=self.base
        for d in ['pkg/DEBIAN','pkg/usr/share/fixture','repo','root/var/lib/dpkg/updates',
                  'root/var/lib/dpkg/info','root/var/lib/dpkg/triggers','lists/partial',
                  'cache/archives/partial','log','etc/apt/sources.list.d','etc/apt/apt.conf.d']:
            (t/d).mkdir(parents=True)
        (t/'root/var/lib/dpkg/status').touch()
        (t/'pkg/usr/share/fixture/data').touch()
        (t/'etc/apt/sources.list').write_text(f'deb [trusted=yes] file:{t}/repo ./\n')
        config=t/'config'
        config.write_text(f'''Dir::Etc "{t}/etc/apt";
Dir::State "{t}";
Dir::State::lists "{t}/lists";
Dir::State::status "{t}/root/var/lib/dpkg/status";
Dir::Cache "{t}/cache";
Dir::Log "{t}/log";
Dir::Bin::dpkg "/usr/bin/dpkg";
DPkg::Options {{ "--root={t}/root"; "--log={t}/log/dpkg"; "--force-not-root"; }};
''')
        # The test runner supplies only an isolated repository and no privileges.
        runner="""import os,runpy,sys
m=runpy.run_path(sys.argv[1])
m['ENV']['APT_CONFIG']=sys.argv[2]
sys.argv=sys.argv[:1]
os.geteuid=lambda:0
m['session']()
"""
        for action,version in [('install','1.0'),('update','2.0'),('reinstall','2.0')]:
            (t/'pkg/DEBIAN/control').write_text(f'Package: git\nVersion: {version}\nArchitecture: all\nPriority: optional\nMaintainer: QA <qa@example.org>\nDescription: Test fixture\n')
            subprocess.run(['dpkg-deb','--build','pkg','repo/test.deb'],cwd=t,check=True,capture_output=True)
            with (t/'repo/Packages').open('w') as f:
                subprocess.run(['dpkg-scanpackages','.'],cwd=t/'repo',stdout=f,stderr=subprocess.PIPE,check=True)
            pins=['git='+version]
            messages=[dict(ids=['git'],action=action),dict(pins=pins,changes=pins)]
            result=subprocess.run([sys.executable,'-I','-c',runner,str(self.helper),str(config)],
                input=''.join(json.dumps(x)+'\n' for x in messages),text=True,timeout=25,capture_output=True)
            self.assertEqual(result.returncode,0,result.stderr)
            events=[json.loads(x) for x in result.stdout.splitlines()]
            self.assertIn({'ready':True},events)
            self.assertEqual(events[-1],{'done':True})
            self.assertIn('configure',[e.get('progress',{}).get('task') for e in events])
            self.assertIn('Version: '+version,(t/'root/var/lib/dpkg/status').read_text())
