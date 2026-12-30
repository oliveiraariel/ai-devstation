"""Run the actual shortcut in an isolated HOME with a delayed fake Podman."""
import shlex
from unittest.mock import patch
from test_batch import module
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

SRC = Path('desktop/src-tauri/src')


class ColdStart(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.data = self.home/'.local/share/ai-devstation'
        self.root = self.data/'sqldeveloper'
        self.root.mkdir(parents=True)
        cred = self.data/'oracle-hr.txt'
        cred.write_text('127.0.0.1:1521/FREEPDB1\nHR\nhr\n')
        cred.chmod(0o600)
        self.out = self.home/'windows'
        pod = self.home/'pod'
        pod.write_text("""#!/bin/sh
case "$1" in
inspect) echo '{"Id":"ID64","Config":{"Labels":{"io.devstation.study":"1"}},"State":{"Running":false}}' | sed 's/^/[/' | sed 's/$/]/';;
start) echo started;;
port) echo 127.0.0.1:1521;;
exec)
  cat > "$HOME/input"
  if grep -q ACCOUNT_ "$HOME/input"; then
    touch "$HOME/waiting"
    sleep 0.25
    echo ACCOUNT_OPEN PDB_READY
  elif [ -f "$HOME/invalid" ]; then
    echo ORA-01017: rejected
    exit 1
  elif [ ! -f "$HOME/listener" ]; then
    touch "$HOME/listener"
    echo ORA-12514: starting >&2
    exit 1
  else
    echo LOGIN_OK TABLES_OK
  fi;;
esac
""".replace('ID64','a'*64))
        pod.chmod(0o700)
        for name in ('sqldeveloper.sh','devstation-launch'):
            exe = self.root/name
            exe.write_text('#!/bin/sh\necho '+name+' >> "$HOME/windows"\nsleep 0.5\n')
            exe.chmod(0o700)
        self.helper = self.data/'helper.py'
        self.helper.write_text((SRC/'hr_connect.py').read_text().replace('/usr/bin/podman',str(pod)))

    def start(self):
        p = subprocess.Popen(['/usr/bin/python3','-I',str(self.helper),'shortcut'],
            env={'HOME':str(self.home),'PATH':'/usr/bin:/bin'},
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.addCleanup(p.wait,10)
        return p

    def test_retry_and_concurrent_click(self):
        first = self.start()
        for _ in range(100):
            if (self.home/'waiting').exists(): break
            time.sleep(.02)
        self.assertTrue((self.home/'waiting').exists())
        second = self.start()
        second.wait(10)
        first.wait(10)
        time.sleep(.2)
        self.assertTrue(self.out.exists(), 'Transient listener failure prevented launch')
        self.assertEqual(self.out.read_text().splitlines(),['sqldeveloper.sh'])

    def test_plain_client_without_hr(self):
        (self.data/'oracle-hr.txt').unlink()
        self.start().wait(5)
        time.sleep(.6)
        self.assertEqual(len(self.out.read_text().splitlines()),1)

    def test_wrong_password_does_not_open_or_retry(self):
        (self.home/'invalid').touch()
        a=module(SRC/'hr_connect.py')
        a.POD=str(self.home/'pod')
        a.DATA=self.data
        with patch.dict('os.environ', HOME=str(self.home)), patch.object(
                a,'verify',wraps=a.verify) as verify, patch.object(a,'running',return_value=False):
            with self.assertRaisesRegex(a.Issue,'login'):
                a.launch()
            self.assertEqual(verify.call_count,1)
        self.assertFalse(self.out.exists())

    def test_readiness_checks_and_timeout(self):
        a=module(SRC/'hr_connect.py')
        a.DATA=self.data
        a.POD=str(self.home/'pod')
        info='[{"Id":"'+'a'*64+'","Config":{"Labels":{"io.devstation.study":"1"}},"State":{"Running":true}}]'
        with patch.object(a,'pod',side_effect=[info,'127.0.0.1:1521','ACCOUNT_OPEN']), patch.object(
                a.time,'monotonic',side_effect=[0,361]), patch.object(a,'verify') as login:
            with self.assertRaisesRegex(a.Issue,'starting'):
                a.check(False)
            login.assert_not_called()

    def test_menu_upgrade_preserves_custom_scripts(self):
        a=module(SRC/'hr_connect.py')
        a.DATA=self.data
        menu=self.root/'devstation-launch'
        original=menu.read_bytes()
        source=self.helper.read_text()
        helper=a.install_launcher(source)
        self.assertEqual(menu.read_bytes(),original)
        menu.write_text('#!/bin/sh\nset -e\nexport JAVA_HOME='+a.JDK+
            '\nexport PATH="$JAVA_HOME/bin:$PATH"\ncd '+shlex.quote(str(self.root))+
            '\nexec ./sqldeveloper.sh\n')
        a.install_launcher(source)
        self.assertIn(str(helper),menu.read_text())
        self.assertTrue(menu.stat().st_mode & 0o100)
        (self.data/'hr-disabled').touch()
        subprocess.run([str(menu)],env={'HOME':str(self.home),'PATH':'/usr/bin:/bin'},timeout=5,check=True)
        time.sleep(.6)
        self.assertEqual(self.out.read_text().splitlines(),['sqldeveloper.sh'])
        self.assertFalse((self.home/'waiting').exists())
