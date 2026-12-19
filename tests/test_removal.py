"""Exercise real receipts, files and history. No privileged command is executed."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from test_batch import module


class Removal(unittest.TestCase):
    def setUp(self):
        self.a=a=module("desktop/src-tauri/src/install.py")
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        a.HOME=Path(tmp.name)
        a.DATA=a.HOME/'.local/share/ai-devstation'
        a.BIN=a.HOME/'.local/bin'
        a.NODE=a.DATA/'node'
        self.con=a.db()
        self.addCleanup(self.con.close)
        self.events=[]
        self.req=dict(ids=['React'],profile='education',dependencies={})

    def project(self,item='React',scope='education'):
        a=self.a
        def create(name,work):
            (work()/'example.txt').write_text('teste')
            return 'done'
        with patch.object(a,'execute',side_effect=create):
            result=a.apply(a.preview([item]),lambda _:None,False,{},scope)
        self.assertEqual(result['rows'][0]['state'],'done',item)
        return a.HOME/result['folder']

    def plan(self,approve=False):
        p=self.a.removal(self.req,self.events.append)
        if approve:
            return self.a.removal(dict(self.req,revision=p['revision']),self.events.append)
        return p

    def test_project_install_remove_reinstall(self):
        for key in sorted(self.a.PROJECTS):
            with self.subTest(key=key):
                self.req['ids']=[key]
                for _ in range(2):
                    root=self.project(key)
                    self.assertTrue(root.is_dir())
                    result=self.plan(True)['rows'][0]
                    self.assertEqual(result['state'],'archived')
                    self.assertFalse(root.exists())
                    archive=Path(result['target'])
                    self.assertEqual(next(archive.glob('*/example.txt')).read_text(),'teste')
                    self.assertEqual(self.plan()['rows'],[])
        self.assertEqual(self.a.history()[0]['operation'],'archived')

    def test_modified_project_retained(self):
        root=self.project()
        (root/'user.sql').write_text('keep')
        self.assertEqual(self.plan()['rows'][0]['state'],'kept')
        self.assertTrue((root/'user.sql').exists())

    def test_drift_invalidates_approval(self):
        root=self.project()
        key=self.plan()['revision']
        (root/'example.txt').write_text('outro')
        with self.assertRaisesRegex(self.a.Stop,'changed'):
            self.a.removal(dict(self.req,revision=key),self.events.append)
        self.assertTrue(root.exists())

    def test_outside_path_rejected(self):
        with self.assertRaises(self.a.Stop):
            self.a.paths('React','../../.config')

    def test_shared_profile_releases_reference_only(self):
        root=self.project()
        self.a.track(self.con,'React','back')
        self.assertEqual(self.plan(True)['rows'][0]['reason'],'shared')
        self.assertTrue(root.exists())
        self.req['profile']='back'
        self.assertEqual(self.plan(True)['rows'][0]['state'],'archived')

    def test_individual_can_remove_multi_profile_tool_after_review(self):
        root=self.project()
        self.a.track(self.con,'React','back')
        self.req.update(profile='single',ids=['React'])
        p=self.plan()
        self.assertEqual(p['rows'][0]['owners'],['back','education'])
        self.assertEqual(p['rows'][0]['state'],'pending')
        self.assertTrue(root.exists())
        self.assertEqual(self.plan(True)['rows'][0]['state'],'archived')
        self.assertEqual(list(self.con.execute("SELECT * FROM uses WHERE tool='React'")),[])

    def test_existing_git_never_claimed(self):
        self.a.track(self.con,'git','education')
        self.assertEqual(self.plan()['rows'][0]['reason'],'prior')

    def test_external_vscode_individual_only(self):
        a=self.a
        root,link,menu=a.paths('code')
        root.mkdir()
        (root/'code').write_text('editor')
        link.parent.mkdir()
        link.symlink_to(root/'bin/code')
        menu.parent.mkdir()
        menu.write_text('Exec='+str(root)+'/bin/code')
        a.track(self.con,'code','education')
        self.assertEqual(self.plan()['rows'][0]['reason'],'prior')
        self.req.update(profile='single',ids=['code'])
        self.assertTrue(self.plan()['rows'][0]['external'])
        self.assertTrue(link.is_symlink())
        self.assertEqual(self.plan(True)['rows'][0]['state'],'archived')
        self.assertFalse(link.is_symlink())

    def test_protected(self):
        for key in ['python3','ca-certificates','npm']:
            self.req.update(profile='single',ids=[key])
            self.assertEqual(self.plan()['rows'][0]['state'],'kept')

    def test_changed_package_is_blocked(self):
        a=self.a
        a.track(self.con,'git','education',{'packages':{'git':'1'}})
        with patch.object(a,'installed',return_value={'git':'2'}):
            self.assertEqual(self.plan()['rows'][0]['reason'],'changed')

    def test_dpkg_guard(self):
        a=self.a
        for text in ['hi |no|no|optional','ii |yes||optional','ii ||yes|optional','ii |||required']:
            with patch.object(a,'run',return_value=text) as run:
                with self.assertRaises(a.Stop):
                    a.removal_packages(['git'])
                self.assertEqual(run.call_count,1)

    def test_apt_cancel_no_loss_of_ownership(self):
        a=self.a
        a.track(self.con,'git','education',{'packages':{'git':'1'}})
        with patch.object(a,'installed',return_value={'git':'1'}), patch.object(a,'removal_packages'),patch.object(Path,'is_file',return_value=True),patch.object(a,'run',side_effect=a.Stop('command')) as run:
            self.assertEqual(self.plan(True)['rows'][0]['state'],'remove_failed')
            self.assertEqual(run.call_args.args,('/usr/bin/pkexec','/usr/bin/dpkg','--remove','git'))
            self.assertTrue(a.read_receipt(self.con,'git'))
            self.assertEqual(a.history()[0]['passed'],0)

    def test_keep_on_dependent_failure(self):
        a=self.a
        self.project('React')
        self.project('Vite')
        self.req['dependencies']={'Vite':['React']}
        with patch.object(a,'remove_one',side_effect=a.Stop('command')) as remove:
            rows=self.plan(True)['rows']
            self.assertEqual([r['id'] for r in rows],['Vite','React'])
            self.assertEqual(remove.call_count,1)
            self.assertEqual(rows[-1]['reason'],'dependency')

    def test_flatpak_user_only(self):
        a=self.a
        with patch.object(a,'run',return_value='') as run:
            self.assertEqual(a.remove_one({'route':'Flatpak','id':'Bruno'}),'removed')
            args=run.call_args_list[0].args
            self.assertIn('--user',args)
            self.assertNotIn('--delete-data',args)

    def test_oracle_keeps_storage(self):
        a=self.a
        token='a'*12
        rec={'Image':'b'*64,'Config':{'Labels':{'io.devstation.storage':token}},'Mounts':[{'Name':'devstation-data-'+token,'Destination':'/opt/oracle/oradata'}]}
        with patch.object(a,'run',side_effect=[json.dumps([rec]),'','','','','']) as run:
            row={'id':a.DBFREE,'signature':'c'*64,'route':'Oracle'}
            self.assertEqual(a.remove_one(row),'removed')
            self.assertTrue((a.DATA/'oracle-volume.json').exists())
            self.assertEqual(run.call_args_list[3].args,(a.POD,'rm','c'*64))

    def test_hr_does_not_drop_data(self):
        with patch.object(self.a,'sql',return_value='LOCK_OK') as sql:
            result=self.a.remove_one(dict(id=self.a.HR,signature='a'*64,route='Oracle'))
            self.assertEqual(result,'locked')
            self.assertNotIn('drop',str(sql.call_args_list).lower())
