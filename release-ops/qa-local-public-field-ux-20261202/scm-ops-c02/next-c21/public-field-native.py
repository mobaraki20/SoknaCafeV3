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
compile(s,str(p),'exec')
p.write_text(s)
subprocess.run([sys.executable,'release-ops/qa-local-public-field-ux-20261202/scm-ops-c02/public_transition_ka_c07.py'],check=True)
