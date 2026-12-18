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
    once("    for _ in range(60):\n        try:\n            code,_=req('/__sokna_route_probe__')","    probe_status=[]\n    for _ in range(60):\n        try:\n            code,_=req('/__sokna_route_probe__')\n            probe_status.append(code)")
    once("    raise RuntimeError('FIXTURE_HTTP_START_FAILED')","    if not (root/'install.lock').exists():\n        log.flush()\n        d=transport['diagnostics'](proc,probe_status)\n        d['fixture_initial_start_log']=(r/'transition-private.log').read_text(errors='replace')[-6000:]\n        (r/'c66-ols-startup-diagnosis.json').write_text(json.dumps(d,indent=2))\n    raise RuntimeError('FIXTURE_HTTP_START_FAILED')")
    # The route and real setup status passed in C67. If the clean origin
    # installation fails, retain exact public error codes and preflight checks
    # (never the CSRF, config, body, passwords, SQL or pairing code).
    anchor="    code,installed=api('install',body);assert code==200 and installed['success'] and installed['installed'] and installed['owner_initialized'] and not installed['paired']"
    witness="""    code,installed=api('install',body)
    if not (code==200 and installed.get('success') and installed.get('installed') and installed.get('owner_initialized') and not installed.get('paired')):
        from urllib.parse import quote
        _,pre=api('preflight',{'csrf':s['csrf'],'storage_dir':str(storage)})
        checks=[{'key':str(x.get('key',x.get('id',x.get('name','')))),'ok':bool(x.get('ok'))} for x in pre.get('preflight',{}).get('checks',[])]
        err={'fixture_only':True,'phase':'origin_setup','http_status':code,'error_code':str(installed.get('code','')),'preflight_ok':pre.get('preflight',{}).get('ok'),'checks':checks,'config_exists':(root/'config.php').exists(),'install_lock_exists':(root/'install.lock').exists()}
        err['startup']=__import__('runpy').run_path(os.path.join(os.getcwd(),'release-ops/qa-local-public-field-ux-20261202/scm-ops-c02/next-c21/public-field-ols-transport.py'))['diagnostics'](proc,[204])
        (r/'c66-ols-startup-diagnosis.json').write_text(json.dumps(err,indent=2))
        raise RuntimeError('OLS_ORIGIN_SETUP_FAILED_'+str(installed.get('code','UNKNOWN')))
"""
    once('\n'+anchor+'\n    pair=dict(', '\n'+witness+'    pair=dict(')
    # Before any stage/upload, an independent SQL dump is actually restored.
    # Retain the distinct guarded automatic backup test and its original meaning.
    once("    if not guarded:\n        dump=r/'pretransition-fixture.sql'","    if not guarded or os.environ.get('QA_PUBLIC_SERVER')=='ols':\n        dump=r/'pretransition-fixture.sql'")
    once("        print('PASS independent fixture backup and restore of all '+str(len(before))+' origin tables before transition',flush=True)","        print('PASS independent fixture backup and restore of all '+str(len(before))+' origin tables before transition',flush=True)\n        if os.environ.get('QA_PUBLIC_SERVER')=='ols':\n            (r/'c66-ols-independent-backup.json').write_text(json.dumps({'status':'PASS_INDEPENDENT_QUIESCENT_SQL_RESTORE_BEFORE_STAGE','dump_sha256':dump_sha,'tables_restored':len(before),'automatic_product_backup':False,'fixture_only':True},indent=2))")
    once("    st=state();assert st['active_version']==proof['target_version']","    # Exact protected paths must stay protected after the new rewrite rules load.\n    for private in ['/config.php','/install.lock','/resources/public-db-backup-profile-v1.json','/emergency-next.php']:\n        status,_=req(private);assert status in (403,404),('PRIVATE_ROUTE',private,status)\n    st=state();assert st['active_version']==proof['target_version']")
    once("    (r/'transition-receipt.json').write_text(json.dumps(result,indent=2)+'\\n');print('PASS '+profile+' in disposable CI only',flush=True)","    if os.environ.get('QA_PUBLIC_SERVER')=='ols':\n        result['runtime_environment']=json.loads((r/'c66-ols-environment.json').read_text())\n        result['independent_pre_stage_backup']=json.loads((r/'c66-ols-independent-backup.json').read_text())\n    (r/'transition-receipt.json').write_text(json.dumps(result,indent=2)+'\\n');print('PASS '+profile+' in disposable CI only',flush=True)")
else:
    once(start,apache)
if os.environ.get('QA_FIELD_SUCCESSOR')=='36C':
    # Establish the first guarded JX transition in this freshly installed origin.
    # This is not a claim about a different, unguarded historical foundation.
    once("    ledger_before=sql(DB,'SELECT * FROM schema_migrations ORDER BY version').splitlines()","""    first_vault=storage/'maintenance-v4/public-db-recovery-v1'
    assert not state().get('previous_version') and not state().get('pending_verification') and not state().get('activation_journal') and not state().get('staged')
    assert not any(e.get('action')=='activate_commit' for e in state().get('history',[]))
    assert not first_vault.exists() or not list(first_vault.glob('*.sokna-db'))
    first_jx_pristine=True
    ledger_before=sql(DB,'SELECT * FROM schema_migrations ORDER BY version').splitlines()""")
    once("    pending=state()['pending_verification'];journal=state()['activation_journal'];marker=storage/'routine-update-v2/activation.lock'","""    pending=state()['pending_verification'];journal=state()['activation_journal'];marker=storage/'routine-update-v2/activation.lock'
    assert first_jx_pristine and guarded and journal.get('lab_db_backup_verified') is True""")
    once("    if registered:\n        result['runtime_environment']", """    result['first_jx_update_automatic_transaction_backup_restored']=True
    result['first_jx_update_no_preexisting_product_backup']=first_jx_pristine
    result['first_jx_backup_scope']='fresh exact guarded JX; actual transaction backup restored independently, not earlier unguarded foundation'
    if registered:
        result['runtime_environment']""")
compile(s,str(p),'exec')
p.write_text(s)
subprocess.run([sys.executable,'release-ops/qa-local-public-field-ux-20261202/scm-ops-c02/public_transition_ka_c07.py'],check=True)
