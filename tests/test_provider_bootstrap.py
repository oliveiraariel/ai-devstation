"""Exercise the same isolated-Python bootstrap used by the native provider."""
import json
from pathlib import Path
import subprocess
import unittest


class ProviderBootstrap(unittest.TestCase):
    def test_isolated_provider_loads_modules_and_rejects_invalid_cloud_action(self):
        base = Path('desktop/src-tauri/src')
        def read(name):
            return (base / name).read_text()
        bootstrap = ("import sys\n"
            "exec(sys.argv[6]); HR_HELPER=sys.argv[5]; "
            "HR_BUNDLE=dict(zip(('hr_create','hr_populate'),sys.argv[3:5])); "
            "exec(sys.argv[1]+'\\n'+sys.argv[2])")
        editor = Path('src/editor/provider.py').read_text()
        script = ("EDITOR={'__name__':'signed_editor'}\nexec(" + json.dumps(editor)
                  + ",EDITOR)\n" + read('shortcuts.py') + '\n' + read('install.py'))
        workspace = read('workspace.py') + '\n' + read('role_profiles.py')
        args = ['/usr/bin/python3','-I','-B','-S','-c',bootstrap,read('oracle_upgrade.py'),
                script,read('hr/hr_create.sql'),read('hr/hr_populate.sql'),read('hr_connect.py'),
                workspace]
        result = subprocess.run(args, input=json.dumps({'cloudBackup':{'op':'due'}})+'\n',
                                capture_output=True,text=True,timeout=15,check=True)
        self.assertEqual(json.loads(result.stdout), {'error':'selection'})
        self.assertEqual(result.stderr, '')


if __name__ == '__main__':
    unittest.main()
