import hashlib,http.cookiejar,json,os,pathlib,shutil,socket,ssl,subprocess,tempfile,time,urllib.request,urllib.error,zipfile
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest()
r=P(os.environ['RUNNER_TEMP'])
build=json.loads((r/'exact-public/source-receipt.json').read_bytes())
q={'file':next(x['file'] for x in build['packages'] if x['kind']=='public-clean'),'sha256':build['clean_sha256'],'version':build['version'],'managed_tree':build['target_tree'],'migrations':13}
original=r/'exact-public'/q['file'];assert H(original.read_bytes())==q['sha256']
f=json.loads((r/'gate/release-decision.json').read_bytes())
assert f['factory_validated_same_zip'] and not f['production_authorized'] and q['sha256'] in f['candidate_zip_sha256']
assert build['source_commit']=='8e4d01955bca16eee9aaa923ef05d6caa553d89d' and build['source_delta'] and not build['delivery_authorized']
z=zipfile.ZipFile(original);names=[x for x in z.namelist() if not x.endswith('/')]
assert len(names)==len(set(names)) and all(not x.startswith('/') and '..' not in P(x).parts for x in names)
expected={x:H(z.read(x)) for x in names}
identity=json.loads(z.read('tools/clean-install-identity-v1.json'))
assert identity['managed_tree_sha256']==q['managed_tree']
p=P(tempfile.mkdtemp(prefix='sokna-exact-apache-clean-'));p.chmod(0o755)
cert=p/'cert.pem';key=p/'key.pem';conf=p/'httpd.conf';started=False
layouts=[('root','localhost',''),('subdomain','cafe-test.example.invalid',''),('folder','folder-test.example.invalid','/cafe')]
results=[]
try:
    for layout,host,base in layouts:
        web=p/layout/'web';root=web/base.lstrip('/') if base else web
        root.mkdir(parents=True);z.extractall(root)
        private=p/layout/'private';private.mkdir()
        sessions=p/layout/'sessions';sessions.mkdir()
        subprocess.run(['sudo','chown','-R','www-data:www-data',str(p/layout)],check=True)
        subprocess.run(['sudo','chmod','700',str(private),str(sessions)],check=True)
    subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1','-subj','/CN=127.0.0.1','-addext','subjectAltName=IP:127.0.0.1','-keyout',str(key),'-out',str(cert)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True)
    with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
    mods=['mpm_prefork','authz_core','authz_host','dir','mime','rewrite','headers','env','setenvif','socache_shmcb','ssl']
    cfg=f'ServerRoot "{p}"\nListen 127.0.0.1:{port}\nServerName localhost\nPidFile "{p}/apache.pid"\nErrorLog "{p}/error.log"\nLogLevel warn\nUser www-data\nGroup www-data\n'
    cfg+=''.join(f'LoadModule {m}_module /usr/lib/apache2/modules/mod_{m}.so\n' for m in mods)
    cfg+='LoadModule php_module /usr/lib/apache2/modules/libphp8.3.so\nTypesConfig /etc/mime.types\n<FilesMatch "\\.php$">\n SetHandler application/x-httpd-php\n</FilesMatch>\nPHPIniDir /etc/php/8.3/apache2\nphp_admin_flag display_errors Off\n<Directory />\n Require all denied\n</Directory>\n'
    for layout,host,base in layouts:
        web=p/layout/'web';sessions=p/layout/'sessions'
        cfg+=f'''<VirtualHost 127.0.0.1:{port}>
ServerName {host}
DocumentRoot "{web}"
SSLEngine on
SSLCertificateFile "{cert}"
SSLCertificateKeyFile "{key}"
php_admin_value session.save_path "{sessions}"
<Directory "{web}">
 Options FollowSymLinks
 AllowOverride All
 Require all granted
</Directory>
</VirtualHost>
'''
    conf.write_text(cfg)
    subprocess.run(['sudo','apache2','-f',str(conf),'-t'],check=True)
    subprocess.run(['sudo','apache2','-f',str(conf),'-k','start'],check=True);started=True
    for _ in range(50):
        try:
            with socket.create_connection(('127.0.0.1',port),timeout=.2):break
        except OSError:time.sleep(.2)
    else:raise RuntimeError('Apache not ready')
    tls=ssl.create_default_context(cafile=str(cert))
    db_version=subprocess.check_output(['php8.3','-r','$p=new PDO("mysql:host=127.0.0.1;port=3306","root","fixture-db-only");echo $p->query("SELECT VERSION()")->fetchColumn();'],text=True).strip()
    assert 'MariaDB' in db_version and db_version.startswith('11.4.')
    for layout,host,base in layouts:
        web=p/layout/'web';root=web/base.lstrip('/') if base else web;private=p/layout/'private'
        jar=http.cookiejar.CookieJar()
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPSHandler(context=tls),urllib.request.HTTPCookieProcessor(jar))
        url=f'https://127.0.0.1:{port}'+base
        def req(path,body=None):
            data=None if body is None else json.dumps(body).encode()
            request=urllib.request.Request(url+path,data=data,headers={'Host':f'{host}:{port}','Content-Type':'application/json'})
            try:res=opener.open(request,timeout=45)
            except urllib.error.HTTPError as ex:res=ex
            with res:return res.status,res.read(),dict(res.headers)
        def api(action,body=None):
            status,raw,_=req('/setup/api.php?action='+action,body)
            return status,json.loads(raw)
        code,start=api('status');assert code==200 and start['success'] is True and not start['setup']['installed']
        pre=start['preflight'];checks={x['id']:x for x in pre['checks']}
        assert pre['ok'] is True and pre['base_path']==base and checks['php_version']['current'].startswith('8.3.') and checks['ext_pdo_mysql']['ok'] and checks['ext_zip']['ok']
        code,raw,headers=req('/__sokna_route_probe__?combined=1')
        route=code==204 and headers.get('X-Sokna-Route-Probe')=='ok';assert route
        # These preflight checks are prerequisites of the actual combined installation,
        # not a rerun of the 72 independent Workspace controls.
        db_name='sokna_apache_combined_'+layout
        body=dict(csrf=start['csrf'],storage_dir=str(private),db=dict(host='127.0.0.1',port='3306',name=db_name,user='root',password='fixture-db-only'),create_database=True,routing_probe_ok=route,owner_password='DisposableOwnerQA-123',emergency_password='DisposableEmergencyQA-123')
        body['db']['pass']=body['db'].pop('password')
        code,installed=api('install',body)
        assert code==200 and installed['success'] is True and installed['installed'] is True and installed['owner_initialized'] is True and installed['paired'] is False,(layout,code,installed.get('code'),installed.get('message'))
        code,raw,_=req('/health');health=json.loads(raw)
        assert code==200 and health['ok'] is True and health['version']==q['version'] and health['applied_migrations']==q['migrations'] and health['pending_migrations']==0 and health['emergency_ready'] is True,(layout,code,health)
        code,end=api('status')
        assert code==200 and end['setup']['installed'] is True and end['setup']['base_path']==base and end['setup']['base_url']==f'https://{host}:{port}'+base
        ledger=json.loads(subprocess.check_output(['sudo','-u','www-data','cat',str(private/'routine-update-v2/state.json')]))
        assert ledger['active_managed_tree_sha256']==q['managed_tree']
        code,_,_=req('/config.php');assert code==403
        assert all(H((root/x).read_bytes())==pin for x,pin in expected.items())
        results.append(dict(layout=layout,php=checks['php_version']['current'],installed=True,owner_initialized=True,migrations=health['applied_migrations'],pending_migrations=0,base_path=base,base_url=end['setup']['base_url'],managed_tree=ledger['active_managed_tree_sha256'],config_protected=True,all_zip_members_unchanged=True,paired=False))
        print('PASS Apache+PHP+MariaDB combined Clean installation:',layout,flush=True)
    assert H(original.read_bytes())==q['sha256'] and len(results)==3
    proof=dict(scope='C07_CONTROLLED_PUBLIC_APACHE_TLS_CLEAN_LAB',package_sha256=q['sha256'],target=q['version'],managed_tree=q['managed_tree'],apache=subprocess.check_output(['apache2','-v'],text=True).splitlines()[0],php_sapi='Apache mod_php 8.3',mariadb=db_version,tls_fixture=True,real_dns=False,production_authorized=False,field_installation=False,package_rebuilt=False,results=results)
    (r/'clean-acceptance.json').write_text(json.dumps(proof,indent=2)+'\n')
finally:
    if started:subprocess.run(['sudo','apache2','-f',str(conf),'-k','stop'],check=False)
    subprocess.run(['sudo','chown','-R',f'{os.getuid()}:{os.getgid()}',str(p)],check=False)
    shutil.rmtree(p,ignore_errors=True)
