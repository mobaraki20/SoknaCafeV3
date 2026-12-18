"""C57 only: exact KE admission + actual Apache managed Emergency and immutable fallback."""
import pathlib,os,subprocess,sys
P=pathlib.Path
assert os.environ['GITHUB_ACTIONS']=='true' and os.environ['RUNNER_ENVIRONMENT']=='github-hosted'
p=P('release-ops/qa-local-public-field-ux-20261202/public-exact-ci/test_first_transition.py')
s=p.read_text()
def once(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
# Existing transition harness, replace only transport with real Apache and PHP module.
# No permission changes to any real installation.
start="""    proc=subprocess.Popen(['php8.3','-d','upload_max_filesize=16M','-d','post_max_size=24M','-S','127.0.0.1:18080','-t',str(root),str(router)],cwd=root,stdout=log,stderr=log)"""
apache="""    import pwd,grp
    conf=r/'c57-httpd.conf'
    modules=['mpm_prefork','authz_core','dir','rewrite','mime','headers','php8.3']
    rows=['ServerRoot "/etc/apache2"','Listen 127.0.0.1:18080','ServerName localhost','PidFile "'+str(r/'c57-httpd.pid')+'"','ErrorLog "'+str(r/'c57-httpd-error.log')+'"','User '+pwd.getpwuid(os.getuid()).pw_name,'Group '+grp.getgrgid(os.getgid()).gr_name]
    for name in modules:
        module='php' if name=='php8.3' else name
        filename='libphp8.3.so' if name=='php8.3' else 'mod_'+name+'.so'
        rows.append('LoadModule '+module+'_module /usr/lib/apache2/modules/'+filename)
    rows += ['TypesConfig /etc/mime.types','DocumentRoot "'+str(root)+'"','<Directory "'+str(root)+'">','AllowOverride All','Require all granted','</Directory>','<FilesMatch "\\\\.php$">','SetHandler application/x-httpd-php','</FilesMatch>','php_value upload_max_filesize 16M','php_value post_max_size 24M','php_flag display_errors Off','php_flag opcache.enable Off','php_value session.save_path "'+str(r/'c57-session')+'"']
    (r/'c57-session').mkdir(exist_ok=True,mode=0o700)
    conf.write_text('\\n'.join(rows)+'\\n')
    proc=subprocess.Popen(['/usr/sbin/apache2','-f',str(conf),'-DFOREGROUND'],cwd=root,stdout=log,stderr=log,start_new_session=True)"""
if os.environ.get('QA_PUBLIC_SERVER')=='ols':
    helper=str(P(__file__).with_name('public-field-ols-transport.py').resolve())
    once(start,"    import runpy\n    transport=runpy.run_path("+repr(helper)+")\n    proc=transport['start'](root,storage,log)")
    once("    if proc is not None and proc.poll() is None:proc.terminate();proc.wait(timeout=10)","    import runpy\n    runpy.run_path("+repr(helper)+")['stop'](proc)")
    once("    for _ in range(60):\n        try:\n            code,_=req('/__sokna_route_probe__')","    probe_status=[]\n    for _ in range(180):\n        try:\n            code,_=req('/__sokna_route_probe__')\n            probe_status.append(code)")
    once("    raise RuntimeError('FIXTURE_HTTP_START_FAILED')","    if not (root/'install.lock').exists():\n        log.flush()\n        d={'initial_probe_http_statuses':probe_status,'process_exit':proc.poll()}\n        q=subprocess.run(['docker','exec','sokna-c66-ols-fixture','tail','-n','40','/usr/local/lsws/logs/error.log'],capture_output=True,text=True)\n        d['ols_startup_error_log']=q.stdout[-6000:] if q.returncode==0 else ''\n        d['fixture_initial_start_log']=(r/'transition-private.log').read_text(errors='replace')[-6000:]\n        (r/'c66-ols-startup-diagnosis.json').write_text(json.dumps(d,indent=2))\n    raise RuntimeError('FIXTURE_HTTP_START_FAILED')")
    # Before any stage/upload, an independent SQL dump is actually restored.
    # Retain the distinct guarded automatic backup test and its original meaning.
    once("    if not guarded:\n        dump=r/'pretransition-fixture.sql'","    if not guarded or os.environ.get('QA_PUBLIC_SERVER')=='ols':\n        dump=r/'pretransition-fixture.sql'")
    once("        print('PASS independent fixture backup and restore of all '+str(len(before))+' origin tables before transition',flush=True)","        print('PASS independent fixture backup and restore of all '+str(len(before))+' origin tables before transition',flush=True)\n        if os.environ.get('QA_PUBLIC_SERVER')=='ols':\n            (r/'c66-ols-independent-backup.json').write_text(json.dumps({'status':'PASS_INDEPENDENT_QUIESCENT_SQL_RESTORE_BEFORE_STAGE','dump_sha256':dump_sha,'tables_restored':len(before),'automatic_product_backup':False,'fixture_only':True},indent=2))")
    once("    st=state();assert st['active_version']==proof['target_version']","    # Exact protected paths must stay protected after the new rewrite rules load.\n    for private in ['/config.php','/install.lock','/resources/public-db-backup-profile-v1.json','/emergency-next.php']:\n        status,_=req(private);assert status in (403,404),('PRIVATE_ROUTE',private,status)\n    st=state();assert st['active_version']==proof['target_version']")
    once("    (r/'transition-receipt.json').write_text(json.dumps(result,indent=2)+'\\n');print('PASS '+profile+' in disposable CI only',flush=True)","    if os.environ.get('QA_PUBLIC_SERVER')=='ols':\n        result['runtime_environment']=json.loads((r/'c66-ols-environment.json').read_text())\n        result['independent_pre_stage_backup']=json.loads((r/'c66-ols-independent-backup.json').read_text())\n    (r/'transition-receipt.json').write_text(json.dumps(result,indent=2)+'\\n');print('PASS '+profile+' in disposable CI only',flush=True)")
else:
    once(start,apache)
compile(s,str(p),'exec')
p.write_text(s)
subprocess.run([sys.executable,'release-ops/qa-local-public-field-ux-20261202/scm-ops-c02/public_transition_ka_c07.py'],check=True)
