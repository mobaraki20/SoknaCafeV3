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
once(start,apache)
# After committed actual new target, check the exact new presentation and routing.
point="    stop();after=snapshot(DB,target_profile['tables']);"
block="""    direct_code,_=req('/emergency-next.php')
    assert direct_code==403, ('DIRECT_INTERNAL_FILE_EXPOSED',direct_code)
    assert req('/emergency-next.php?ui=managed')[0]==403
    assert req('/config.php')[0]==403
    def managed_client():
        return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    def mreq(opener,action='',fields=None):
        data=None if fields is None else urllib.parse.urlencode(fields).encode()
        code,rawpage=req('/emergency.php?ui=managed'+('&action='+action if action else ''),data,opener,{'Content-Type':'application/x-www-form-urlencoded'})
        return code,rawpage.decode()
    def login_managed():
        op=managed_client()
        code,page=mreq(op);assert code==200 and 'ui=managed&amp;action=login' in page
        code,page=mreq(op,'login',{'csrf':token(page),'emergency_password':body['emergency_password']})
        assert code==200 and 'id="forward-readiness"' in page and 'ui=managed&amp;action=logout' in page
        return op,page
    op,page=login_managed()
    assert 'id="recovery-evidence"' in page and 'کنترل اولیه برقرار' in page and 'مجوز نصب یا اثبات پشتیبان نیست' in page
    assert 'امکان بازگردانی فعلی احراز نشده' in page or 'شناسه نقطه بازیابی معتبر در وضعیت فعلی ثبت نشده' in page
    assert 'href="recovery.php"' in page and 'href="emergency.php"' in page
    # Bare immutable endpoint still works independently with its old form.
    bare=req('/emergency.php',opener=op)
    assert bare[0]==200 and b'id="forward-readiness"' not in bare[1]
    # Fail closed: make a single managed file diverge; no activation, no mutation
    # of product or business state is performed by the view.
    path=root/'assets/staff-app/public-hall-transport.js';saved=path.read_bytes()
    try:
        path.write_bytes(saved+b'\\n/* disposable C57 mismatch */\\n')
        code,page=mreq(op);assert code==200 and 'تمامیت درخت فایل‌ها با مرجع معتبر احراز نشده' in page and 'id="forward-readiness"' in page
        assert re.search(r'id="public-package"[^>]*disabled',page)
    finally:path.write_bytes(saved)
    code,page=mreq(op);assert code==200 and 'کنترل اولیه برقرار' in page
    code,page=mreq(op,'logout',{'csrf':token(page)});assert code==200 and 'id="forward-readiness"' not in page and 'ui=managed&amp;action=login' in page
    c57_checks={'apache_actual':True,'direct_managed_file_refused':True,'protected_config_refused':True,'managed_auth_and_form_route':True,'stable_bare_entry_preserved':True,'truthful_initial_forward_and_restore_status':True,'tree_mismatch_disables_stage':True,'restored_tree_and_logout':True,'host_verified':False}
    (r/'c57-emergency-ui-receipt.json').write_text(json.dumps(c57_checks,indent=2)+'\\n')
"""
once(point,block+point)
once("    (r/'transition-receipt.json').write_text(json.dumps(result,indent=2)", "    result['c57_emergency_ui']=c57_checks\n    (r/'transition-receipt.json').write_text(json.dumps(result,indent=2)")
compile(s,str(p),'exec')
p.write_text(s)
subprocess.run([sys.executable,'release-ops/qa-local-public-field-ux-20261202/scm-ops-c02/public_transition_ka_c07.py'],check=True)
