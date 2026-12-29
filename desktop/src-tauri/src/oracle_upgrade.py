"""Cold-copy migration for the managed Oracle Free HR study environment only.
Loaded with the bundled install adapter. No SQL or container names supplied by the UI.
"""
import contextlib

FREE_IMAGE = 'container-registry.oracle.com/database/free:latest'


def ora_info(name,optional=False):
    data=run(POD,'inspect','--type','container',name,optional=optional,seconds=10)
    return json.loads(data)[0] if data else None


def ora_sql(name,text,seconds=20,root=False):
    header='whenever oserror exit failure\nwhenever sqlerror exit failure\nset echo off heading off feedback off pagesize 0 linesize 500 trimout on define off serveroutput on size unlimited\n'
    if not root:
        header+='alter session set container=FREEPDB1;\n'
    out=run(POD,'exec','-i',name,'sqlplus','-L','-s','/ as sysdba',
            data=header+text+'\nexit\n',seconds=seconds)
    if re.search(r'(ORA|SP2|PLS)-\d+',out):
        raise Stop('oracle_verify')
    return out.strip()


def ora_version(name):
    value=ora_sql(name,"select version_full from v$instance where status='OPEN';",6)
    if not re.fullmatch(r'23[.]\d{1,2}[.]\d{1,3}(?:[.]\d+){0,2}',value):
        raise Stop('oracle_version')
    return '.'.join(value.split('.')[:3])


def ora_wait(name):
    for _ in range(120):
        try:
            return ora_version(name)
        except Stop:
            time.sleep(4)
    raise Stop('oracle_start')


def ora_owned(info,token):
    return (re.fullmatch('[a-f0-9]{12}',token) and
            info['Config']['Labels'].get('io.devstation.study')=='1' and
            info['Config']['Labels'].get('io.devstation.storage')==token and
            any(m.get('Name')=='devstation-data-'+token and m.get('Destination')=='/opt/oracle/oradata'
                for m in info['Mounts']))


def ora_scope(name):
    # Do not silently leave another PDB, user or active client behind.
    check=ora_sql(name,"""select 'SAFE' from dual where
      not exists (select 1 from v$pdbs where name not in ('PDB$SEED','FREEPDB1'))
      and not exists (select 1 from dba_users where oracle_maintained='N')
      and not exists (select 1 from v$session where type='USER' and username is not null
                      and sid<>to_number(sys_context('USERENV','SID')));""",root=True)
    if check!='SAFE':
        raise Stop('oracle_scope')
    check=ora_sql(name,"""select 'HR_ONLY' from dual where
      exists (select 1 from dba_users where username='HR' and account_status='OPEN')
      and not exists (select 1 from dba_users where oracle_maintained='N' and username not in ('HR','PDBADMIN'))
      and not exists (select 1 from dba_objects where owner='PDBADMIN' and generated='N')
      and not exists (select 1 from dba_scheduler_jobs where owner='HR')
      and not exists (select 1 from dba_db_links where owner='HR')
      and not exists (select 1 from dba_external_tables where owner='HR');""")
    if check!='HR_ONLY':
        raise Stop('oracle_scope')


def ora_summary(name):
    data=ora_sql(name,"""declare n number;
    begin
      for t in (select table_name from dba_tables where owner='HR' and temporary='N'
                and nested='NO' and nvl(secondary,'N')='N' and table_name not like 'BIN$%' order by table_name) loop
        execute immediate 'select count(*) from HR.'||dbms_assert.enquote_name(t.table_name,false) into n;
        dbms_output.put_line('T:'||t.table_name||':'||n);
      end loop;
      for o in (select object_type,object_name,status from dba_objects where owner='HR'
                and generated='N' and object_name not like 'BIN$%' order by object_type,object_name,status) loop
        dbms_output.put_line('O:'||o.object_type||':'||o.object_name||':'||o.status);
      end loop;
    end;
    /""".replace('\n    /','\n/'),seconds=180)
    tables={line.split(':')[1] for line in data.splitlines() if line.startswith('T:')}
    if not set('EMPLOYEES COUNTRIES REGIONS LOCATIONS DEPARTMENTS JOBS JOB_HISTORY'.split())<=tables:
        raise Stop('oracle_verify')
    return hashlib.sha256(data.encode()).hexdigest()


def ora_login(name):
    cred=DATA/'oracle-hr.txt'
    if cred.is_symlink() or not cred.is_file() or cred.stat().st_mode & 0o077:
        raise Stop('oracle_login')
    lines=cred.read_text().splitlines()
    if len(lines)!=3 or lines[1]!='HR' or not re.fullmatch(r'hr|[a-zA-Z0-9]{8,64}',lines[2]):
        raise Stop('oracle_login')
    result=run(POD,'exec','-i',name,'sqlplus','-L','-s','/nolog',seconds=15,
               data='whenever sqlerror exit failure\nconnect HR/"'+lines[2]+'"@localhost:1521/FREEPDB1\n'
                    "set heading off feedback off\nselect 'LOGIN_OK' from dual where user='HR';\nexit\n")
    if 'LOGIN_OK' not in result or 'ORA-' in result:
        raise Stop('oracle_login')


def ora_journal():
    return DATA/'oracle-pending-v1.json'


def ora_plan():
    journal=ora_journal()
    if journal.exists():
        entry=json.loads(journal.read_text())
        return dict(recover=True,signature=entry['old'],target='Restaurar banco original')
    info=ora_info(ORACLE)
    token=info['Config']['Labels'].get('io.devstation.storage','')
    if not ora_owned(info,token) or not info['State']['Running'] or not re.fullmatch('[a-f0-9]{64}',info['Id']):
        raise Stop('oracle_scope')
    version=ora_version(ORACLE)
    cached=json.loads((DATA/'public-sources-v1.json').read_text()).get(DBFREE,{})
    target=cached.get('version','')
    if (cached.get('cached') is not False or not 0<=time.time()-cached.get('checked',0)<86400 or
        not re.fullmatch(r'23[.]\d{1,2}[.]\d{1,3}',target)):
        raise Stop('oracle_version')
    if tuple(map(int,target.split('.')))<=tuple(map(int,version.split('.'))):
        raise Stop('current')
    ora_scope(ORACLE)
    run(POD,'secret','exists','devstation-'+token)
    return dict(signature=info['Id'],before=version,wanted=target,target=version+' → '+target+' · HR')


def ora_pipe(src,dst):
    # Stream tar/dump without buffering gigabytes in the desktop process.
    with subprocess.Popen(src,env=ENV,cwd='/',stdout=subprocess.PIPE,stderr=subprocess.DEVNULL) as proc:
        try:
            run2=subprocess.run(dst,env=ENV,cwd='/',stdin=proc.stdout,stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL,timeout=1800)
            proc.stdout.close()
            if run2.returncode or proc.wait(timeout=20):
                raise Stop('oracle_copy')
        finally:
            if proc.poll() is None:
                proc.kill()


def ora_pump(name,mode):
    if mode not in ('EXPORT','IMPORT'):
        raise Stop('oracle_copy')
    # Only scratch containers receive this temporary directory object.
    result=ora_sql(name,"""create or replace directory DEVSTATION_TMP as '/tmp';
declare
  h number;
  s varchar2(40);
  st ku$_Status;
begin
  h:=dbms_datapump.open('MODE_HERE','SCHEMA');
  dbms_datapump.add_file(h,'ds_hr.dmp','DEVSTATION_TMP');
  dbms_datapump.add_file(h,'ds_hr.log','DEVSTATION_TMP',filetype=>dbms_datapump.ku$_file_type_log_file);
  dbms_datapump.metadata_filter(h,'SCHEMA_EXPR','IN (''HR'')');
  dbms_datapump.start_job(h);
  loop
    dbms_datapump.get_status(h,dbms_datapump.ku$_status_job_error + dbms_datapump.ku$_status_job_status,5,s,st);
    if bitand(st.mask,dbms_datapump.ku$_status_job_error)<>0 then
      raise_application_error(-20002,'Data Pump error');
    end if;
    exit when s in ('COMPLETED','STOPPED');
  end loop;
  if s<>'COMPLETED' then raise_application_error(-20001,'Data Pump stopped'); end if;
  dbms_output.put_line('PUMP_OK');
end;
/
drop directory DEVSTATION_TMP;""".replace('MODE_HERE',mode),seconds=1800)
    if 'PUMP_OK' not in result:
        raise Stop('oracle_copy')


def ora_stage(name,volume,token,image):
    ident=run(POD,'run','-d','--name',name,'--label','io.devstation.stage='+volume,
               '--secret=devstation-'+token+',target=oracle_pwd','-v',
               'devstation-data-'+volume+':/opt/oracle/oradata',image)
    if not re.fullmatch('[0-9a-f]{64}',ident):
        raise Stop('oracle_start')
    return ident


def ora_restore(entry):
    old=entry['old']
    if not re.fullmatch('[a-f0-9]{64}',old) or not re.fullmatch('[a-f0-9]{12}',entry['new']):
        raise Stop('oracle_recovery')
    prior=ora_info(old)
    if not ora_owned(prior,entry['token']) or prior['Id']!=old:
        raise Stop('oracle_recovery')
    current=ora_info(ORACLE,True)
    if current and current['Id']!=old:
        if not ora_owned(current,entry['new']):
            raise Stop('oracle_recovery')
        run(POD,'stop','--time','180',current['Id'])
        run(POD,'rename',current['Id'],'devstation-failed-'+entry['new'])
    if prior['Name'].lstrip('/')!=ORACLE:
        run(POD,'rename',old,ORACLE)
    if not prior['State']['Running']:
        run(POD,'start',old)
    if ora_wait(ORACLE)!=entry['before']:
        raise Stop('oracle_recovery')
    ora_journal().unlink()


def ora_upgrade(row,con):
    if row.get('recover'):
        ora_restore(json.loads(ora_journal().read_text()))
        row['state']='restored'
        return
    ora_login(ORACLE)
    report(task='download')
    info=ora_info(ORACLE)
    if info['Id']!=row['signature']:
        raise Stop('changed')
    lite=info['Config']['Labels'].get('io.devstation.edition')=='lite'
    source=FREE_IMAGE+'-lite' if lite else FREE_IMAGE
    run(POD,'pull',source,seconds=2400)
    image=run(POD,'image','inspect','--format','{{.Id}}',source)
    info=ora_info(ORACLE)
    token=info['Config']['Labels']['io.devstation.storage']
    old=info['Id']
    if old!=row['signature'] or not ora_owned(info,token) or not all(
            re.fullmatch('(?:sha256:)?[0-9a-f]{64}',v) for v in [image,info['Image']]):
        raise Stop('changed')
    if image.split(':')[-1]==info['Image'].split(':')[-1]:
        raise Stop('oracle_version')
    if shutil.disk_usage(HOME).free<16*1024**3:
        raise Stop('oracle_space')
    new,copy=secrets.token_hex(6),secrets.token_hex(6)
    volume='devstation-data-'+new
    clone='devstation-data-'+copy
    stage='devstation-stage-'+new
    backup='devstation-backup-'+new
    if token in (new,copy) or new==copy:
        raise Stop('conflict')
    entry=dict(old=old,token=token,new=new,before=row['before'])
    candidate=reader=None
    journal=ora_journal()
    switch=False
    # A failed trial must not fill the disk on repeated checks.
    created_volume=created_secret=keep_target=created_clone=False
    try:
        report(task='database')
        run(POD,'secret','create','devstation-'+new,'-',data='Ds9'+secrets.token_hex(12))
        created_secret=True
        run(POD,'volume','create',volume)
        created_volume=True
        candidate=ora_stage(stage,new,new,image)
        if ora_wait(candidate)!=row['wanted']:
            raise Stop('oracle_version')
        ora_scope(ORACLE)
        if footprint(DBFREE)!=old:
            raise Stop('changed')
        run(POD,'volume','create',clone)
        created_clone=True
        with journal.open('x') as f:
            json.dump(entry,f)
            f.flush()
            os.fsync(f.fileno())
        switch=True
        report(task='backup')
        run(POD,'stop','--time','180',old)
        ora_pipe([POD,'volume','export','devstation-data-'+token],[POD,'volume','import',clone,'-'])
        reader=ora_stage('devstation-read-'+copy,copy,token,info['Image'])
        if ora_wait(reader)!=row['before']:
            raise Stop('oracle_verify')
        ora_scope(reader)
        expected=ora_summary(reader)
        report(task='exportHR')
        ora_pump(reader,'EXPORT')
        ora_pipe([POD,'exec',reader,'cat','/tmp/ds_hr.dmp'],
                 [POD,'exec','-i',candidate,'sh','-c','umask 077; cat > /tmp/ds_hr.dmp'])
        run(POD,'stop','--time','180',reader)
        report(task='importHR')
        ora_pump(candidate,'IMPORT')
        report(task='checkHR')
        ora_login(candidate)
        if ora_summary(candidate)!=expected:
            raise Stop('oracle_verify')
        run(POD,'stop','--time','180',candidate)
        run(POD,'rm',candidate)
        candidate=None
        run(POD,'rename',old,backup)
        keep_target=True
        start_database(new,image,lite)
        if ora_wait(ORACLE)!=row['wanted'] or ora_summary(ORACLE)!=expected:
            raise Stop('oracle_verify')
        ora_login(ORACLE)
        with con:
            for item in (DBFREE,HR):
                if read_receipt(con,item):
                    con.execute('UPDATE receipts SET detail=? WHERE tool=?',(json.dumps(receipt(item)),item))
        journal.unlink()
        switch=False
        row['target']=row['wanted']+' · Backup '+backup
    except Exception as ex:
        if switch:
            report(task='rollback')
            try:
                ora_restore(entry)
            except Exception:
                raise Stop('oracle_recovery') from ex
            raise Stop('oracle_back') from ex
        raise
    finally:
        for ident in (reader,candidate):
            if ident:
                with contextlib.suppress(Exception):
                    run(POD,'rm','-f',ident)
        # Never delete a pre-existing volume, database or backup.
        if created_clone:
            run(POD,'volume','rm',clone,optional=True)
        if not keep_target:
            if created_volume:
                run(POD,'volume','rm',volume,optional=True)
            if created_secret:
                run(POD,'secret','rm','devstation-'+new,optional=True)
