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
            self.assertEqual(run.call_args_list[0].args,('/usr/bin/pkexec','/usr/lib/devstation/beta-2-22/remove-packages','pt-remove','git'))
            self.assertTrue(a.read_receipt(self.con,'git'))
            self.assertEqual(a.history()[0]['passed'],0)

    def test_batch_partial_failure_preserves_only_remaining_receipt(self):
        a=self.a
        for item in ('git','Podman'):
            a.track(self.con,item,'education',{'packages':{a.APT[item]:'1'}})
        def versions(names):
            return {name:'1' for name in names}
        with patch.object(a,'installed',side_effect=versions), patch.object(a,'removal_packages'), patch.object(Path,'is_file',return_value=True), patch.object(a,'run',side_effect=[a.Stop('command'),'git rc\npodman ii']) as run:
            rows=self.plan(True)['rows']
            self.assertEqual({r['id']:r['state'] for r in rows},{'git':'removed','Podman':'remove_failed'})
            self.assertEqual(run.call_count,2)
            self.assertTrue(a.read_receipt(self.con,'Podman'))
            self.assertFalse(a.read_receipt(self.con,'git'))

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
        rec=self.study_record('a')
        with patch.object(self.a,'run',return_value=json.dumps([rec])), patch.object(self.a,'sql',side_effect=['OPEN','','LOCK_OK']) as sql:
            result=self.a.remove_one(dict(id=self.a.HR,signature='a'*64,route='Oracle'))
            self.assertEqual(result,'locked')
            self.assertNotIn('drop',str(sql.call_args_list).lower())

    def test_individual_warns_instead_of_vetoing_catalog_dependency(self):
        self.project('React')
        self.project('Vite')
        self.req.update(profile='single',ids=['React'],dependencies={'Vite':['React']})
        row=self.plan()['rows'][0]
        self.assertEqual(row['affected'],['Vite'])
        self.assertEqual(self.plan(True)['rows'][0]['state'],'archived')
        self.assertTrue(self.a.read_receipt(self.con,'Vite'))

    def test_sql_first_launch_archive_rechecks_approval(self):
        a=self.a
        root,menu=a.paths(a.DESKTOP)
        root.mkdir()
        menu.parent.mkdir(exist_ok=True)
        (root/'devstation-launch').write_text('test')
        menu.write_text('Exec="'+str(root/'devstation-launch')+'"')
        a.track(self.con,a.DESKTOP,'education',a.receipt(a.DESKTOP))
        settings=root/'settings'
        settings.write_text('first')
        plan=self.plan()
        self.assertTrue(plan['rows'][0]['modified'])
        settings.write_text('second')
        with self.assertRaisesRegex(a.Stop,'changed'):
            a.removal(dict(self.req,revision=plan['revision']),self.events.append)
        self.assertTrue(root.exists())
        row=self.plan(True)['rows'][0]
        self.assertEqual(row['state'],'archived')
        self.assertEqual((Path(row['target'])/'0-sqldeveloper/settings').read_text(),'second')

    def test_removal_hierarchy_for_each_selection_order(self):
        import itertools
        a=self.a
        items=[a.HR,a.DBFREE,'Podman']
        for order in itertools.permutations(items):
            self.req.update(profile='single',ids=list(order),
                            dependencies={a.HR:[a.DBFREE],a.DBFREE:['Podman']})
            def inspect(item,*args):
                return dict(id=item,state='pending',route=a.ROUTES[item])
            with patch.object(a,'inspect_removal',side_effect=inspect), patch.object(a,'remove_one',return_value='removed') as remove:
                self.plan(True)
                self.assertEqual([call.args[0]['id'] for call in remove.call_args_list],items)

    def test_studies_packages_in_private_dpkg_database(self):
        import subprocess, shutil
        if not all(shutil.which(x) for x in ('dpkg','dpkg-query','dpkg-deb')) or not Path('/usr/sbin/ldconfig').exists():
            self.skipTest('Debian tools required')
        a=self.a
        root=a.HOME/'sandbox'
        db=root/'var/lib/dpkg'
        for name in ('updates','info','triggers'):
            (db/name).mkdir(parents=True)
        (db/'status').touch()
        pkg=a.HOME/'pkg'
        (pkg/'DEBIAN').mkdir(parents=True)
        data=pkg/'usr/share/fixture'
        data.mkdir(parents=True)
        opts=['--root='+str(root),'--log='+str(root/'log'),'--force-not-root','--no-triggers']
        items=['git','venv','Podman','OpenJDK 17','bsdtar']
        for item in ['python3',*items]:
            name=a.APT[item]
            (pkg/'DEBIAN/control').write_text(f'Package: {name}\nVersion: 1.0\nArchitecture: all\nPriority: optional\nMaintainer: QA <qa@example.org>\nDescription: Fixture\n')
            (data/name).touch()
            deb=root/(name+'.deb')
            subprocess.run(['dpkg-deb','--build',pkg,deb],check=True,capture_output=True)
            subprocess.run(['dpkg',*opts,'-i',deb],check=True,stdout=subprocess.DEVNULL)
            (data/name).unlink()
            if item!='python3': a.track(self.con,item,'education',dict(route='APT',packages={name:'1.0'}))
        original=a.run
        requests=[]
        def isolated(cmd,*args,**kw):
            if cmd=='/usr/bin/dpkg-query':
                return original(cmd,'--admindir='+str(db),*args,**kw)
            if cmd=='/usr/bin/pkexec':
                requests.append(args[2:])
                self.assertEqual(args[:2],('/usr/lib/devstation/beta-2-22/remove-packages','pt-remove'))
                return original('/usr/bin/dpkg',*opts,'--remove',*args[2:],**kw)
            self.assertEqual(cmd,'/usr/bin/dpkg')
            return original(cmd,*opts,*args,**kw)
        with patch.object(a,'run',side_effect=isolated), patch.object(Path,'is_file',return_value=True):
            self.assertEqual(len(a.installed(a.packages(items))),5)
            rows=self.plan(True)['rows']
            self.assertEqual([r['state'] for r in rows],['removed']*5,rows)
            self.assertEqual(len(requests),1)
            self.assertCountEqual(requests[0],a.packages(items))
            self.assertFalse(a.installed(a.packages(items)))
            self.assertEqual(a.installed(['python3']),{'python3':'1.0'})

    def study_record(self,letter):
        return dict(Id=letter*64,State={'Running':True},
            Config={'Labels':{'io.devstation.study':'1','io.devstation.storage':'123456789abc'}},
            Mounts=[dict(Name='devstation-data-123456789abc',Destination='/opt/oracle/oradata')])

    def test_reactivate_after_container_replacement(self):
        a=self.a
        old,new=self.study_record('a'),self.study_record('b')
        a.HR_HELPER=Path('desktop/src-tauri/src/hr_connect.py').read_text()
        credentials=a.DATA/'oracle-hr.txt'
        credentials.write_text('127.0.0.1:1521/FREEPDB1\nHR\nhr\n')
        credentials.chmod(0o600)
        marker=a.DATA/'hr-disabled'
        with patch.object(a,'run',return_value=json.dumps([old])),patch.object(a,'sql',side_effect=['OPEN','','LOCK_OK']):
            a.remove_one(dict(id=a.HR,route='Oracle',signature=old['Id']))
        self.assertEqual(marker.read_text(),'volume:123456789abc')
        def pod(cmd,op,*args,**kw):
            return {'inspect':json.dumps([new]),'port':'127.0.0.1:1521','secret':''}[op]
        def resume(login):
            with patch.object(a,'run',side_effect=pod),patch.object(a,'sql',side_effect=['DS_READY','HR_FOUND','HR_OK','LOCKED','','HR_READY']) as sql,patch.object(a.subprocess,'run') as execute:
                execute.return_value.returncode=0
                execute.return_value.stdout=login
                execute.return_value.stderr=""
                result=a.oracle(a.HR)
                self.assertEqual(result,'done')
                self.assertIn('alter user HR account unlock;', [call.args[0] for call in sql.call_args_list])
                self.assertIn('user_tables',execute.call_args.kwargs['input'])
                self.assertFalse(marker.exists())
        resume('LOGIN_OK\nTABLES_OK')
        marker.write_text(old['Id'])
        with self.assertRaisesRegex(a.Stop,'hr_volume'):
            a.resume_hr(new)
        a.track(self.con,a.DBFREE,'education',dict(signature=new['Id']))
        with self.con:
            self.con.executemany('INSERT INTO operations VALUES (0,?,?)',[(a.HR,'locked'),(a.DBFREE,'removed'),(a.DBFREE,'done')])
        resume('LOGIN_OK\nTABLES_OK')
        marker.write_text('volume:123456789abc')
        with self.assertRaisesRegex(a.Stop,'hr_login'):
            resume('ORA-28000')
        self.assertTrue(marker.exists())
        marker.write_text('volume:aaaaaaaaaaaa')
        with self.assertRaisesRegex(a.Stop,'hr_volume'):
            a.resume_hr(new)
        self.assertEqual(credentials.read_text().splitlines()[-1],'hr')

    def test_unowned_lock_stays_locked(self):
        a=self.a
        with patch.object(a,'hr_ready',return_value=False), patch.object(a,'sql') as sql:
            with self.assertRaisesRegex(a.Stop,'hr_locked'):
                a.resume_hr(self.study_record('b'))
            sql.assert_not_called()
