import tempfile,sqlite3,unittest
from pathlib import Path
from unittest.mock import patch
from test_batch import module

class Beta16(unittest.TestCase):
    def setUp(self):
        self.a=module('desktop/src-tauri/src/install.py')
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home=Path(temp.name)
    def test_clock_not_network(self):
        a=self.a
        self.assertEqual(a.apt_reason(100,b'Release file for test is not valid yet (invalid for another 3h)'), 'apt_clock')
        self.assertEqual(a.apt_reason(100,'não é válido até o momento'.encode()),'apt_clock')
        self.assertEqual(a.apt_reason(100,b'could not resolve host'),'apt_dns')
        with patch.object(a.urllib.request,'urlopen',side_effect=OSError()),patch.object(a,'run',return_value=None):
            self.assertEqual(a.clock_check(),'unknown')
    def test_volume_mismatch(self):
        a=self.a
        with patch.object(a,'run',return_value='[{"Config":{"Labels":{"io.devstation.study":"1"}},"State":{"Running":true}}]'),self.assertRaisesRegex(a.Stop,'hr_volume'):
            a.oracle(a.HR)
    def test_uninstall_keep_data(self):
        u=module('packaging/uninstall.py')
        h=self.home
        root=h/'.local/opt/ai-devstation'
        active=root/'1.6.0-beta.1'
        old=root/'1.5.0-beta.1'
        for folder in (active,old):
            folder.mkdir(parents=True)
            for f in ('desktop','managed'): (folder/f).touch()
        (active/'notes').write_text('keep')
        data=h/'.local/share/ai-devstation'
        data.mkdir(parents=True)
        with sqlite3.connect(data/'operations.sqlite') as db:
            db.executescript('create table operations(id); insert into operations values(1); create table receipts(id);insert into receipts values(2);')
        u.remove(h,active,False,True)
        self.assertTrue((old/'desktop').exists())
        self.assertTrue((active/'notes').exists())
        self.assertFalse((active/'desktop').exists())
        self.assertEqual(db.execute('select * from receipts').fetchall(),[(2,)])
        self.assertEqual(db.execute('select * from operations').fetchall(),[])
    def test_unmanaged(self):
        u=module('packaging/uninstall.py')
        with self.assertRaises(ValueError): u.remove(self.home,self.home,True,True)
