"""Public metadata only. Bundled before install.py for the read-only lookup command."""
import concurrent.futures
import json
import os
import re
import tempfile
import time
from urllib.parse import urlsplit, urljoin, quote

STABLE = re.compile(r'v?([0-9]{1,6}(?:\.[0-9]{1,7}){1,5})',re.I)
LIMIT = 4_000_000


def stable(value):
    match = STABLE.fullmatch(str(value))
    return match[1] if match else None


def newest(values):
    return max(filter(None,map(stable,values)),key=lambda s:tuple(map(int,s.split('.'))),default=None)


def endpoints():
    # Each tuple describes a parser and an immutable root of trust.
    oracle='https://www.oracle.com/'
    catalog={
        DESKTOP:[('rpm',oracle+'database/sqldeveloper/technologies/download/'),
                 ('rpm',oracle+'apac/database/sqldeveloper/technologies/download/'),
                 ('rpm',oracle+'database/sqldeveloper/')],
        EXT:[('gallery','https://marketplace.visualstudio.com/_apis/public/gallery/extensionquery'),
             ('market','https://marketplace.visualstudio.com/items?itemName=Oracle.sql-developer')],
        DBFREE:[('tags','https://container-registry.oracle.com/v2/database/free/tags/list'),
                ('free',oracle+'database/free/get-started/'),('free',oracle+'database/free/')],
        'SQLcl':[('sqlcl',oracle+'database/sqldeveloper/technologies/sqlcl/'),
                 ('sqlcl',oracle+'tools/downloads/sqlcl-downloads.html')],
        'Dart':[('version','https://storage.googleapis.com/dart-archive/channels/stable/release/latest/VERSION')],
        'Flutter SDK':[('flutter','https://storage.googleapis.com/flutter_infra_release/releases/releases_linux.json')],
        'Phoenix':[('hex','https://hex.pm/api/packages/phoenix')],
        'MongoDB':[('mongo','https://downloads.mongodb.org/current.json')],
        'Go':[('golang','https://go.dev/dl/?mode=json')],
        'Gradle':[('version','https://services.gradle.org/versions/current')],
        'PHP':[('php','https://www.php.net/releases/index.php?json&version=8')],
        'Firefox':[('firefox','https://product-details.mozilla.org/1.0/firefox_versions.json')],
        'Google Chrome':[('chrome','https://googlechromelabs.github.io/chrome-for-testing/last-known-good-versions.json')],
    }
    for k,p in {**JS,**GLOBAL,'npm':'npm','gateway':'openclaw'}.items():
        root='https://registry.npmjs.org/'+quote(p,safe='@')
        catalog[k]=[('npm',root+'/latest'),('dist',root)]
    for k,p in {**PYTHON,'uv':'uv','HTTPie':'httpie','Poetry':'poetry','pip':'pip'}.items():
        catalog[k]=[('pypi','https://pypi.org/pypi/'+p+'/json'),
                    ('simple','https://pypi.org/simple/'+p.lower()+'/')]
    for k,p in FLAT.items():
        if k=='MySQL Workbench':
            catalog[k]=[('workbench','https://dev.mysql.com/downloads/workbench/')]
            continue
        catalog.setdefault(k,[]).append(('flat','https://flathub.org/api/v2/appstream/'+p))
    for k,p in PHP.items():
        catalog[k]=[('composer','https://repo.packagist.org/p2/'+p+'.json'),
                    ('packagist','https://packagist.org/packages/'+p+'.json')]
    for k,p in RUST.items():
        catalog[k]=[('crate','https://crates.io/api/v1/crates/'+p)]
    for k,p in GO.items():
        catalog[k]=[('module','https://proxy.golang.org/'+p+'/@latest')]
    for k,p in {'Entity Framework Core':'microsoft.entityframeworkcore',
                'ASP.NET Core':'microsoft.aspnetcore.app.ref','Blazor':'microsoft.aspnetcore.components.web'}.items():
        catalog[k]=[('nuget','https://api.nuget.org/v3-flatcontainer/'+p+'/index.json')]
    for k in ('Rails','Sinatra'):
        catalog[k]=[('gem','https://rubygems.org/api/v1/versions/'+k.lower()+'.json')]
    for k,p in {'Spring Boot':'org/springframework/boot/spring-boot','Quarkus':'io/quarkus/quarkus-core',
                'Ktor':'io/ktor/ktor-server-core','JUnit':'org/junit/jupiter/junit-jupiter-api',
                'Micronaut':'io/micronaut/micronaut-core','Kotlin':'org/jetbrains/kotlin/kotlin-stdlib'}.items():
        catalog[k]=[('maven','https://'+h+'/maven2/'+p+'/maven-metadata.xml')
                    for h in ('repo.maven.apache.org','repo1.maven.org')]
    repos={'git':'git/git','gh':'cli/cli','code':'microsoft/vscode',
           'node':'nodejs/node','python3':'python/cpython','Podman':'containers/podman',
           'DBeaver':'dbeaver/dbeaver','Neovim':'neovim/neovim','Caddy':'caddyserver/caddy',
           'CMake':'Kitware/CMake','Helm':'helm/helm','Docker Compose':'docker/compose',
           'Composer':'composer/composer','Redis':'redis/redis','Valkey':'valkey-io/valkey',
           'Elixir':'elixir-lang/elixir','Rust + Cargo':'rust-lang/rust','kubectl':'kubernetes/kubernetes',
           'VSCodium':'VSCodium/vscodium','Insomnia':'Kong/insomnia','Bruno':'usebruno/bruno',
           'bridge':'oliveiraariel/adaptive-ai-orchestrator',
           **{k:'oliveiraariel/'+r for k,r in REPOS.items()}}
    for k,p in repos.items():
        api='https://api.github.com/repos/'+p
        catalog.setdefault(k,[]).extend([('release',api+'/releases/latest'),
                                         ('history',api+'/releases?per_page=12')])
    return catalog


def parse_source(kind,body):
    if kind=='workbench':
        return newest(re.findall(r'(?i)mysql-workbench-community[-_](\d+\.\d+\.\d+)(?=[-_.])',body))
    if kind=='rpm':
        return newest(s.replace('-','.') for s in re.findall(r'sqldeveloper-([0-9.-]+)\.noarch\.rpm',body,re.I))
    if kind=='free':
        return newest(re.findall(r'oracle-(?:ai-)?database-free-\d+(?:ai|c)-(\d+\.\d+\.\d+)-\d+\.el\d+\.x86_64\.rpm',body,re.I))
    if kind=='sqlcl':
        return newest(s.replace('-','.') for s in re.findall(r'sqlcl-([0-9.-]+)\.zip',body,re.I))
    if kind=='market':
        if 'oracle.sql-developer' not in body.lower():
            return None
        return newest(re.findall(r'(?i)(?:itemprop=["\x27]version["\x27][^>]*content=["\x27]|"Version"\s*:\s*")(\d+(?:\.\d+){2,4})["\x27]',body))
    if kind=='maven':
        return newest(re.findall(r'<version>([^<]+)</version>',body))
    d=json.loads(body)
    if kind=='history':
        return newest(r.get('tag_name') for r in d if r.get('draft') is False and r.get('prerelease') is False)
    if kind=='gallery':
        for ext in d['results'][0]['extensions']:
            if ext['publisher']['publisherName'].lower()=='oracle' and ext['extensionName']=='sql-developer':
                return newest(v['version'] for v in ext['versions'] if not any(
                    p['key']=='Microsoft.VisualStudio.Code.PreRelease' and str(p['value']).lower()=='true'
                    for p in v.get('properties',[])))
    if kind=='tags' and d['name']=='database/free':
        return newest(re.sub(r'-amd64$','',t) for t in d['tags'] if re.fullmatch(r'23\.\d+\.\d+(?:-amd64)?',t))
    if kind=='release' and d.get('draft') is False and d.get('prerelease') is False:
        return stable(d['tag_name'])
    if kind=='pypi':
        if not d['info'].get('yanked'):
            return stable(d['info']['version'])
    if kind=='simple':
        files=d.get('files',[])
        return newest(m[1] for f in files if not f.get('yanked')
                      and (m:=re.match(r'^[^-]+-([0-9.]+?)(?:-|[.]tar[.]gz$)',f['filename'])))
    if kind=='dist': return stable(d['dist-tags']['latest'])
    if kind=='flat':
        return stable(d.get('release_version')) or newest(v.get('version') for v in d.get('releases',[]) if v.get('type','stable')=='stable')
    if kind=='composer':
        return newest(v['version'] for v in next(iter(d['packages'].values())))
    if kind=='packagist': return newest(d['package']['versions'])
    if kind=='gem': return newest(v['number'] for v in d if not v.get('prerelease'))
    if kind=='crate': return stable(d['crate']['max_stable_version'])
    if kind=='module': return stable(d['Version'])
    if kind=='nuget': return newest(d['versions'])
    if kind=='hex': return stable(d['latest_stable_version'])
    if kind=='flutter':
        return newest(v['version'] for v in d['releases'] if v['channel']=='stable' and v['hash']==d['current_release']['stable'])
    if kind=='mongo': return newest(v['version'] for v in d['versions'] if v.get('production_release') and not v.get('development_release'))
    if kind=='golang': return newest(v['version'].removeprefix('go') for v in d if v['stable'])
    if kind=='firefox': return stable(d['LATEST_FIREFOX_VERSION'])
    if kind=='chrome': return stable(d['channels']['Stable']['version'])
    if kind in ('npm','version','php'): return stable(d['version'])


def permitted(root,url):
    # Never expand trust to another origin, accept credentials or downgrade TLS.
    try:
        a,b=urlsplit(root),urlsplit(url)
        if b.scheme!='https' or b.netloc!=a.netloc or len(url)>500 or re.search(r'[\x00-\x20\\]',url):
            return False
        if a.netloc=='www.oracle.com':
            return b.path.startswith('/') and any(s in b.path.lower() for s in ('sqldev','sqlcl','database/free'))
        if a.netloc=='api.github.com':
            return b.query==a.query and (b.path==a.path or bool(re.fullmatch(r'/repositories/\d+/releases(?:/latest)?',b.path)))
        return b.path.rstrip('/')==a.path.rstrip('/') and b.query==a.query
    except ValueError:
        return False


def fetch_source(kind,root,url,deadline):
    import subprocess
    for _ in range(4):
        remaining=deadline-time.monotonic()
        if remaining<0.15 or not permitted(root,url):
            raise ValueError('source')
        cmd=['/usr/bin/curl','--disable','--silent','--proto','=https','--max-filesize',str(LIMIT),
             '--max-time',str(round(min(remaining,4),2)),'--connect-timeout','2',
             '--user-agent','AI-DevStation/0.1 (github.com/oliveiraariel/ai-devstation)',
             '--write-out','\n%{http_code}\n%{redirect_url}']
        if kind=='gallery':
            payload={'filters':[{'criteria':[{'filterType':7,'value':'Oracle.sql-developer'}],
                                 'pageNumber':1,'pageSize':1}],'flags':17}
            cmd+=['-H','Content-Type: application/json','-H','Accept: application/json;api-version=7.1-preview.1',
                  '--data-binary',json.dumps(payload)]
        if kind=='simple':
            cmd+=['-H','Accept: application/vnd.pypi.simple.v1+json']
        proc=subprocess.run([*cmd,url],capture_output=True,timeout=min(remaining+0.3,5),
                            cwd='/',env={'PATH':'/usr/bin:/bin','LC_ALL':'C'})
        if proc.returncode or len(proc.stdout)>LIMIT+600:
            raise ValueError('download')
        body,status,redirect=proc.stdout.decode('utf8','replace').rsplit('\n',2)
        if status=='200':
            return url,body
        if status not in ('301','302','303','307','308'):
            raise ValueError('http')
        url=redirect
    raise ValueError('redirect')


def resolve(key,options,previous,deadline):
    choices=list(options)
    if previous:
        for kind,root in options:
            if time.time()-previous['checked']>86400:
                break
            if previous['kind']==kind and permitted(root,previous['url']):
                choices.insert(0,(kind,previous['url']))
                break
    seen=set()
    while choices and time.monotonic()<deadline:
        kind,url=choices.pop(0)
        if url in seen:
            continue
        seen.add(url)
        try:
            root=next(r for k,r in options if kind==k and permitted(r,url))
            final,body=fetch_source(kind,root,url,deadline)
            value=parse_source(kind,body)
            if value:
                return dict(version=value,kind=kind,url=final,host=urlsplit(final).hostname,
                            checked=int(time.time()),alternate=final!=options[0][1],cached=False)
            # Rediscover a moved download page only from the vendor's own index.
            if kind in ('rpm','free','sqlcl') and len(seen)<=3:
                for link in re.findall(r'href=["\x27]([^"\x27]+)',body,re.I):
                    target=urljoin(final,link)
                    if (permitted(root,target) and target not in seen and 'download' in target.lower()
                        and len(choices)<3 and not urlsplit(target).query):
                        choices.append((kind,target))
        except Exception:
            continue
    return previous


def read_sources(path,catalog):
    try:
        if path.is_symlink() or path.stat().st_size>256_000:
            return {}
        records=json.loads(path.read_text())
        result={}
        for key,row in records.items():
            if key not in catalog or not isinstance(row,dict):
                continue
            if not stable(row.get('version')) or type(row.get('checked'))!=int or not 0<=time.time()-row['checked']<30*86400:
                continue
            url=row.get('url')
            if isinstance(url,str) and any(k==row.get('kind') and permitted(root,url) for k,root in catalog[key]):
                result[key]=dict(version=stable(row['version']),checked=row['checked'],kind=row['kind'],
                                 url=url,host=urlsplit(url).hostname,alternate=url!=catalog[key][0][1],cached=True)
        return result
    except (OSError,ValueError,AttributeError,TypeError):
        return {}


def registry_updates(ids):
    catalog=endpoints()
    file=DATA/'public-sources-v1.json'
    records=read_sources(file,catalog)
    if ids==['cache']:
        return records
    # Fixed public catalog, independent of the user's installed applications.
    deadline=time.monotonic()+16
    def lookup(key):
        return key,resolve(key,catalog[key],records.get(key),deadline)
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
        result={k:v for k,v in pool.map(lookup,catalog) if v}
    tmp=None
    try:
        DATA.mkdir(parents=True,mode=0o700,exist_ok=True)
        if not DATA.is_symlink():
            with tempfile.NamedTemporaryFile('w',dir=DATA,delete=False) as stream:
                tmp=Path(stream.name)
                json.dump(result,stream)
            os.replace(tmp,file)
    except OSError:
        if tmp:
            tmp.unlink(missing_ok=True)
    return result
