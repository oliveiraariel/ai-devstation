"""Oracle migration control flow with simulated Podman/SQL responses, never a live DB."""
import json
import tempfile
import time
from pathlib import Path
from unittest import TestCase
from unittest.mock import Mock,patch


class Oracle39(TestCase):
    def setUp(self):
        n=self.n={'__name__':'test'}
        for module in ('oracle_upgrade','install'):
            exec(Path('desktop/src-tauri/src/'+module+'.py').read_text(),n)
        home=tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        root=n['DATA']=n['HOME']=Path(home.name)
        self.old='1'*64
        self.token='a'*12
        self.item=n['DBFREE']
        self.req=dict(action='update',ids=[self.item])
        (root/'public-sources-v1.json').write_text(json.dumps({self.item:{
            'checked':time.time(),'version':'23.26.4','cached':False}}))
        self.record=dict(Id=self.old,Name=n['ORACLE'],State=dict(Running=True),Image='2'*64,
            Config=dict(Labels={'io.devstation.study':'1','io.devstation.storage':self.token}),
            Mounts=[dict(Name='devstation-data-'+self.token,Destination='/opt/oracle/oradata')])
        self.calls=[]
        def cmd(*args,**kwargs):
            self.calls.append(args)
            if args[1:3]==('image','inspect'): return '3'*64
            return ''
        self.fake=dict(run=cmd,ora_info=Mock(return_value=self.record),
            ora_version=Mock(return_value='23.26.0'),ora_scope=Mock(),ora_login=Mock(),
            ora_stage=Mock(side_effect=['4'*64,'5'*64]),
            ora_wait=Mock(side_effect=['23.26.4','23.26.0','23.26.4']),
            footprint=Mock(return_value=self.old),ora_pipe=Mock(),ora_pump=Mock(),
            ora_summary=Mock(return_value='same'),start_database=Mock())
        disk=patch('shutil.disk_usage',return_value=Mock(free=32*1024**3))
        disk.start()
        self.addCleanup(disk.stop)

    def apply(self,approve=True):
        plan=self.n['maintenance'](self.req,self.fail)
        self.assertEqual(plan['rows'][0]['state'],'pending')
        return self.n['maintenance'](dict(self.req,oracle=approve,revision=plan['revision']),lambda r:None)['rows'][0]

    def test_verification_uses_instance_not_image(self):
        with patch.dict(self.n,ora_sql=Mock(return_value='23.26.4.0.0')):
            self.assertEqual(self.n['ora_version']('trial'),'23.26.4')
        with patch.dict(self.n,ora_sql=Mock(return_value='19.0.0.0.0')):
            with self.assertRaises(self.n['Stop']):
                self.n['ora_version']('trial')

    def test_review_requires_consent(self):
        with patch.dict(self.n,self.fake):
            with self.assertRaisesRegex(self.n['Stop'],'approval'):
                self.apply(False)
            self.n['ora_login'].assert_not_called()
            self.assertFalse(any(c[1] in ('stop','pull') for c in self.calls))

    def test_unmanaged_and_reinstall_blocked(self):
        self.record['Mounts']=[]
        with patch.dict(self.n,self.fake):
            for a in ('update','reinstall'):
                p=self.n['maintenance'](dict(self.req,action=a),self.fail)
                self.assertEqual(p['rows'][0]['state'],'blocked')

    def test_scope_fails_closed(self):
        with patch.dict(self.n,ora_sql=Mock(side_effect=['SAFE',''])):
            with self.assertRaisesRegex(self.n['Stop'],'oracle_scope'):
                self.n['ora_scope']('old')

    def test_no_downtime_if_latest_is_not_expected(self):
        self.fake['ora_wait']=Mock(return_value='23.26.0')
        with patch.dict(self.n,self.fake):
            self.assertEqual(self.apply()['reason'],'oracle_version')
            self.assertFalse(any(c[1]=='stop' for c in self.calls))
            self.n['start_database'].assert_not_called()

    def test_switch_and_keep_original(self):
        with patch.dict(self.n,self.fake):
            row=self.apply()
            self.assertEqual(row['state'],'done')
            self.assertIn('devstation-backup-',row['target'])
            self.assertEqual([x.args[1] for x in self.n['ora_pump'].call_args_list],['EXPORT','IMPORT'])
            self.assertEqual(self.n['ora_summary'].call_count,3)
            self.assertEqual(self.n['ora_login'].call_count,3)
            self.assertFalse(self.n['ora_journal']().exists())
            self.assertFalse(any(('rm' in c and (self.old in c or 'devstation-data-'+self.token in c)) for c in self.calls))

    def test_bad_table_counts_trigger_restore(self):
        self.fake['ora_summary']=Mock(side_effect=['original','different'])
        self.fake['ora_wait']=Mock(side_effect=['23.26.4','23.26.0','23.26.0'])
        self.record['State']['Running']=False
        with patch.dict(self.n,self.fake):
            self.record['State']['Running']=True
            def stop_reader(*args):
                self.record['State']['Running']=False
            self.n['ora_pump'].side_effect=stop_reader
            self.assertEqual(self.apply()['reason'],'oracle_back')
            self.assertIn((self.n['POD'],'start',self.old),self.calls)
            self.n['start_database'].assert_not_called()
            self.assertFalse(self.n['ora_journal']().exists())

    def test_interrupted_migration(self):
        self.record['State']['Running']=False
        self.fake['ora_wait']=Mock(return_value='23.26.0')
        with patch.dict(self.n,self.fake):
            journal=self.n['ora_journal']()
            journal.write_text(json.dumps(dict(old=self.old,new='b'*12,token=self.token,before='23.26.0')))
            self.assertEqual(self.apply()['state'],'restored')
            self.assertFalse(journal.exists())
            self.assertIn((self.n['POD'],'start',self.old),self.calls)

    def test_lite_upgrade_keeps_edition(self):
        self.record['Config']['Labels']['io.devstation.edition']='lite'
        with patch.dict(self.n,self.fake):
            self.assertEqual(self.apply()['state'],'done')
            self.assertIn((self.n['POD'],'pull',self.n['FREE_IMAGE']+'-lite'),self.calls)
            self.assertIs(self.n['start_database'].call_args.args[-1],True)
