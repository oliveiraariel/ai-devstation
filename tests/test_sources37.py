"""The public lookup uses the same bundled code as the desktop, without network access."""
import json
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch


class Sources(unittest.TestCase):
    def setUp(self):
        self.ns=n={'__name__':'metadata'}
        for p in ['sources','install']:
            exec(Path('desktop/src-tauri/src/'+p+'.py').read_text(),n)
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        n['DATA']=Path(d.name)
        self.parse=n['parse_source']
        self.catalog=n['endpoints']()

    def test_scope(self):
        self.assertEqual(len(self.ns['ROUTES']),145)
        self.assertEqual(set(self.ns['ROUTES'])-set(self.catalog)-set(self.ns['APT']),{'Oracle HR'})
        for options in self.catalog.values():
            for _,url in options:
                self.assertTrue(self.ns['permitted'](url,url))

    def test_oracle(self):
        self.assertEqual(self.parse('rpm','sqldeveloper-26.2.0-186.2220.noarch.rpm'),'26.2.0.186.2220')
        self.assertEqual(self.parse('free','oracle-ai-database-free-26ai-23.26.4-1.el8.x86_64.rpm'),'23.26.4')
        self.assertEqual(self.parse('tags',json.dumps(dict(name='database/free',tags=['latest','23.26.3-amd64','23.26.4-lite','23.26.5-beta']))),'23.26.3')
        self.assertEqual(self.parse('market','Oracle.sql-developer <meta itemprop="version" content="26.3.2">'),'26.3.2')
        ext=dict(publisher=dict(publisherName='Oracle'),extensionName='sql-developer',
                 versions=[dict(version='26.3.2'),dict(version='27.0.0',properties=[
                     dict(key='Microsoft.VisualStudio.Code.PreRelease',value='true')])])
        self.assertEqual(self.parse('gallery',json.dumps(dict(results=[dict(extensions=[ext])]))),'26.3.2')
        ext['publisher']['publisherName']='ThirdParty'
        self.assertIsNone(self.parse('gallery',json.dumps(dict(results=[dict(extensions=[ext])]))))

    def test_stable(self):
        self.assertEqual(self.parse('maven','<version>3.8.0</version><version>3.10.0</version><version>4.0.0-RC1</version>'),'3.10.0')
        self.assertIsNone(self.parse('release','{"prerelease":true,"draft":false,"tag_name":"v9.1.1"}'))
        self.assertIsNone(self.parse('pypi','{"info":{"version":"1.2.3","yanked":true}}'))
        self.assertEqual(self.parse('nuget','{"versions":["1.0","2.0-rc1"]}'),'1.0')
        self.assertEqual(self.parse('dist','{"dist-tags":{"latest":"1.2.0","beta":"1.3.0"}}'),'1.2.0')
        self.assertEqual(self.parse('composer','{"packages":{"a/b":[{"version":"v1.2.3"},{"version":"dev-main"}]}}'),'1.2.3')

    def test_cache_recovery_and_expiry(self):
        key=self.ns['DESKTOP']
        def moved(kind,root,url,deadline):
            if url==self.catalog[key][0][1]:
                raise ValueError()
            return url,'sqldeveloper-26.2.0-186.2220.noarch.rpm'
        with patch.dict(self.ns,{'endpoints':lambda:{key:self.catalog[key]},'fetch_source':moved}):
            row=self.ns['registry_updates']([])[key]
            self.assertTrue(row['alternate'])
            self.assertFalse(row['cached'])
            self.assertTrue(self.ns['registry_updates'](['cache'])[key]['cached'])
            with patch.dict(self.ns,{'fetch_source':lambda *args:None}):
                self.assertTrue(self.ns['registry_updates']([])[key]['cached'])
            with patch('time.time',return_value=time.time()+32*86400):
                self.assertFalse(self.ns['registry_updates'](['cache']))

    def test_discovery_and_redirect(self):
        n=self.ns
        root=self.catalog[n['DESKTOP']][0][1]
        new='https://www.oracle.com/database/sqldeveloper/new-download/'
        for attack in ['http://www.oracle.com/database/free/','https://www.oracle.com.evil/database/free/',
                       'https://user@www.oracle.com/database/free/','https://localhost/database/free/']:
            self.assertFalse(n['permitted'](root,attack))
        def discover(kind,base,url,deadline):
            return url,'sqldeveloper-26.2.0-186.2220.noarch.rpm' if url==new else '<a href="'+new+'">'
        with patch.dict(n,{'fetch_source':discover}):
            row=n['resolve'](n['DESKTOP'],[('rpm',root)],None,time.monotonic()+2)
            self.assertEqual(row['url'],new)
        with patch('subprocess.run',return_value=subprocess.CompletedProcess([],0,b'\n302\nhttps://evil.example/rpm')) as run:
            with self.assertRaises(ValueError):
                n['fetch_source']('rpm',root,root,time.monotonic()+2)
            self.assertEqual(run.call_count,1)
