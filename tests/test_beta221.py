"""No system changes. Validate package selection and preservation of earlier labs."""
import json
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch
from test_batch import module


class FullOracle(unittest.TestCase):
    def test_existing_lite_database_preserved(self):
        a=module('desktop/src-tauri/src/install.py')
        record=dict(Config=dict(Labels={'io.devstation.study':'1','io.devstation.edition':'lite'}))
        with patch.object(a,'run',return_value=json.dumps([record])) as run:
            with self.assertRaisesRegex(a.Stop,'oracle_legacy'):
                a.oracle(a.DBFREE)
            self.assertEqual(run.call_count,1)
            self.assertEqual(run.call_args.args[1],'inspect')

    def test_saved_volume_not_replaced(self):
        a=module('desktop/src-tauri/src/install.py')
        with tempfile.TemporaryDirectory() as home, patch.object(a,'run',return_value=None) as run:
            a.DATA=Path(home)
            saved=a.DATA/'oracle-volume.json'
            saved.write_text('{"lite":true}')
            with self.assertRaisesRegex(a.Stop,'oracle_legacy'):
                a.oracle(a.DBFREE)
            self.assertEqual(saved.read_text(),'{"lite":true}')
            self.assertEqual(run.call_count,1)


class Removal(unittest.TestCase):
    def setUp(self):
        m=runpy.run_path('packaging/remove-packages.py')
        self.command=m['removal_command']
        self.catalog={'git':['git']}

    def test_self_only(self):
        for lang in ('pt','en'):
            self.assertEqual(self.command(lang+'-uninstall',[],self.catalog),
                ['/usr/bin/dpkg','--remove','devstation-beta-2-21'])

    def test_refuse_unknown_and_unsafe_arguments(self):
        for mode,names in [('pt-remove',[]),('en-remove',['--force-all']),('pt-remove',['git','git']),
                           ('pt-remove',['other']),('pt-uninstall',['git']),('pt-install',['git'])]:
            with self.assertRaises(ValueError):
                self.command(mode,names,self.catalog)

    def test_held_and_protected_packages(self):
        for status in ['hi |no|no|optional','ii |yes|no|required','ii |no|yes|optional','ii |no|no|important']:
            with patch('subprocess.check_output',return_value=status),self.assertRaises(ValueError):
                self.command('pt-remove',['git'],self.catalog)

    def test_validated_command(self):
        with patch('subprocess.check_output',return_value='ii |no|no|optional'):
            self.assertEqual(self.command('en-remove',['git'],self.catalog),
                ['/usr/bin/dpkg','--remove','git'])
