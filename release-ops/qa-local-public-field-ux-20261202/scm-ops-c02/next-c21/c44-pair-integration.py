"""HN3 + KC exact product sources, existing HTTP setup, real signed Local relay,
actual MariaDB; existing C32 synthetic TLS bridge is the terminal boundary only.
No native Windows operation, no release candidate modification, no real device.
"""
import os, pathlib, hashlib, io, zipfile, json, subprocess, time, urllib.request, urllib.error, urllib.parse, http.cookiejar, datetime, uuid, ssl
P=pathlib.Path; H=lambda b:hashlib.sha256(b).hexdigest()
assert os.getenv('GITHUB_ACTIONS')=='true' and os.getenv('RUNNER_ENVIRONMENT')=='github-hosted' and os.getenv('SOKNA_QA_DISPOSABLE')=='YES'
assert os.getenv('QA_DB_PASSWORD')=='synthetic-cp116-ci-only'
r=P(os.environ['RUNNER_TEMP']).resolve();here=P(__file__).resolve().parent
out=r/'c44-pair-receipts';out.mkdir(); os.umask(0o077)
receipt={'status':'FAIL','source_commit':os.environ['GITHUB_SHA'],'scope':'EXACT_PRODUCT_HTTP_SIGNED_RELAY_MARIADB_SYNTHETIC_HTTPS_BOUNDARY','checks':{},'real_device':False,'real_push':False,'native_activation':'NOT_RUN','distribution_authorized':False}
procs=[]
def save(): (out/'c44-pair-receipt.json').write_text(json.dumps(receipt,indent=2))
def ck(v,n):
    receipt['checks'][n]=bool(v);save()
    if not v:raise RuntimeError(n)
def readzip(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names=z.namelist();assert z.testzip() is None and len(names)==len(set(names))
        assert all(not P(n).is_absolute() and '..' not in P(n).parts and '\\' not in n for n in names)
        return {n:z.read(n) for n in names if not n.endswith('/')}
def write(d,root):
    for n,v in d.items():
        p=root/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(v)
def managed_same(d,root):return all((root/n).is_file() and (root/n).read_bytes()==v for n,v in d.items())
def start(args,name,cwd=None,env=None):
    f=(r/(name+'.log')).open('wb');p=subprocess.Popen(args,cwd=cwd,env=env,stdout=f,stderr=f);f.close();procs.append(p);return p
def php(script,*args,stdin=None,ca=None):
    cmd=['php','-d','error_reporting=-1','-d','display_errors=1','-d','log_errors=1']
    if ca:cmd+=['-d','openssl.cafile='+str(ca)]
    return subprocess.run(cmd+[str(script),*map(str,args)],input=stdin,capture_output=True,timeout=100)
# Do not follow redirects or send any requests beyond this fixture.
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
jar=http.cookiejar.CookieJar();opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect(),urllib.request.HTTPCookieProcessor(jar))
def request(path,body=None,cookie=None,form=False):
    assert path.startswith('/') and not path.startswith('//')
    headers={'Accept':'application/json'}
    if body is not None:headers['Content-Type']='application/x-www-form-urlencoded' if form else 'application/json'
    if cookie:headers['Cookie']=cookie
    data=None if body is None else (urllib.parse.urlencode(body).encode() if form else json.dumps(body).encode())
    try: resp=opener.open(urllib.request.Request('http://127.0.0.1:18080'+path,data=data,headers=headers),timeout=45)
    except urllib.error.HTTPError as e:resp=e
    with resp:return resp.status,resp.read(),resp.headers

def api(path,body=None,cookie=None):
    status,raw,_=request(path,body,cookie)
    try:d=json.loads(raw)
    except ValueError:raise RuntimeError('NON_JSON_HTTP_'+str(status)+'_'+path.split('?')[0]) from None
    if status>=400:receipt['last_http_error']={'path':path.split('?')[0],'status':status,'code':str(d.get('error',''))[:100]};save()
    return status,d
try:
    diag=os.getenv('C44_DIAGNOSTIC_ONLY')=='YES'
    original=(r/'hn3/LOCAL-231HN3-CUMULATIVE-HL-QA-NOT-INSTALL.zip').read_bytes();k=(r/'kc/PUBLIC-35KC-DEVICE-CLEAN-QA-NOT-INSTALL.zip').read_bytes()
    ck(H(original)=='db9f436772b1832683f1014e0963a1bf5286a8bca2ddcde1083e6196ead21782' and H(k)=='beb2a0de7377060d142b13e34836dbcb10e614f7e45a48ebf34426f0dc34941d','exact_original_HN3_KC_bytes')
    old=readzip(original);om=json.loads(old['release-set.json']);oldweb=old['artifacts/local/web.zip'];ck(H(oldweb)=='4b1594e58a632e144271fd6ad26484f5df0cd96c8b528756392833429b74fa3e','original_web_pin')
    if diag:h=original
    else:
        h=(r/'hn3-short/LOCAL-231HN3-C44-SHORT-IDENTITY-QA-NOT-INSTALL.zip').read_bytes()
        proof=json.loads((r/'hn3-short/source-receipt.json').read_text());gate=json.loads((r/'c44-gate/release-decision.json').read_text())
        ck(H(h)=='67214a7f8042640a04f557ded2618e70763b3380998fa9adba94d8d95db2083c' and H(h)==proof['sha256'] and proof['original_sha256']==H(original) and H(h) in gate['candidate_zip_sha256'] and gate['factory_validated_same_zip'] and not gate['production_authorized'],'exact_short_identity_prior_factory_candidate')
    outer=readzip(h);m=json.loads(outer['release-set.json']);web=outer['artifacts/local/web.zip']
    ck(m['status']=='QA_ONLY_NOT_INSTALL' and not m['for_install'] and not m['production_pass'] and m['signature'] is None and H(web)==m['artifacts']['local-web']['sha256'],'HN3_quarantine_and_web_pin')
    if not diag:
        a,b=readzip(oldweb),readzip(web)
        ck(set(a)==set(b) and {n for n in a if a[n]!=b[n]}=={'VERSION.txt','resources/SHARED_STAFF_UI_MANIFEST.json'} and m['supported_baselines']==om['supported_baselines'] and m['database']==om['database'],'only_identity_metadata_changes')
        ck(len(b['VERSION.txt'].decode().strip())<=64 and b['VERSION.txt'].decode().strip()==m['targets']['local']['version'],'short_identity_contract')
    local=readzip(web);public=readzip(k);lroot=r/'next-c21/HK';proot=r/'empty-public';storage=r/'private-public';storage.mkdir()
    write(local,lroot);write(public,proot)
    # Standard Setup fixture creation is required for this new cross-product test;
    # it is not a new clean or migration acceptance for Local.
    q=php(here/'next-db-setup.php',lroot,lroot,out)
    ck(q.returncode==0 and b'PASS baseline actual setup' in q.stdout,'fresh_exact_HN3_database_fixture')
    router=r/'c44-router.php'
    router.write_text("<?php\n$p=parse_url($_SERVER['REQUEST_URI'],PHP_URL_PATH);if(in_array($p,['/emergency.php','/recovery.php','/setup/api.php','/setup/index.php'],true))return false;require "+repr(str(proot/'index.php'))+";\n")
    start(['php','-S','127.0.0.1:18080','-t',str(proot),str(router)],'c44-public',cwd=proot)
    for _ in range(50):
        try:
            if request('/__sokna_route_probe__')[0]==204:break
        except OSError:pass
        time.sleep(.2)
    else:raise RuntimeError('PUBLIC_HTTP_NOT_READY')
    st,s=api('/setup/api.php?action=status');ck(st==200 and s['success'] and not s['setup']['installed'],'fresh_KC_setup_fixture')
    body=dict(csrf=s['csrf'],storage_dir=str(storage),db=dict(host='127.0.0.1',port='3306',name='sokna_clean_disposable_qa',user='root',password=os.environ['QA_DB_PASSWORD']),create_database=True,routing_probe_ok=True,owner_password='DisposableOwnerQA-123',emergency_password='DisposableEmergencyQA-123');body['db']['pass']=body['db'].pop('password')
    st,s=api('/setup/api.php?action=install',body);ck(st==200 and s['success'] and s['installed'] and not s['paired'],'actual_KC_setup_for_pair')
    paircode=s['pairing_code'];del s,body
    # Reuse the previously qualified local TLS bridge; no real Push endpoint.
    bridge=r/'c44-bridge';bridge.mkdir();cert=r/'c44-qa-cert.pem';key=r/'c44-qa-key.pem'
    subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-sha256','-nodes','-days','1','-subj','/CN=127.0.0.1','-addext','subjectAltName=IP:127.0.0.1','-keyout',str(key),'-out',str(cert)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True)
    start(['python',str(here/'hm-bridge-c32.py'),str(bridge),str(cert),str(key)],'c44-bridge')
    for _ in range(50):
        if (bridge/'port').is_file():break
        time.sleep(.1)
    else:raise RuntimeError('BRIDGE_NOT_READY')
    def local_call(mode,stdin=None):
        q=php(here/'c44-pair-local.php',mode,stdin=stdin,ca=cert)
        if q.returncode:
            # Keep detailed logs private; export only failure class and bounded known fixture check.
            (r/'c44-local-failure.log').write_bytes(q.stderr)
            import re
            found=re.search(rb'RuntimeException: ([A-Za-z0-9_]+)',q.stderr)
            receipt['local_failure']={'mode':mode,'exit':q.returncode,'check':found.group(1).decode() if found else 'unclassified'};save()
            raise RuntimeError('LOCAL_'+mode+'_FAILED')
        return json.loads(q.stdout)
    identity=local_call('pair',paircode.encode());del paircode
    ck(identity['paired'],'actual_Local_pairing_client')
    if diag:
        hb=local_call('heartbeat');ck(not hb['success'] and hb['http_status']==500 and hb['code']=='public_internal_error','actual_original_signed_heartbeat_HTTP500')
        q=php(here/'c44-version-contract.php');ck(q.returncode==0,'actual_KC_ConnectivityService_version_contract');v=json.loads(q.stdout)
        ck(v['status']=='CONFIRMED_EXACT_HN3_HEARTBEAT_VERSION_COLUMN_OVERFLOW' and v['sqlstate']=='22001' and v['driver_code']==1406 and v['short_version_roundtrip'] and v['diagnostic_rollback'],'actual_SQLSTATE_22001_and_exact_short_roundtrip')
        receipt.update(status=v['status'],version_contract=v,original_hn3_sha256=H(original),kc_clean_sha256=H(k));save();print(receipt['status']);raise SystemExit(0)
    expected={'expected_installation_id':identity['installation_id'],'expected_projection_id':identity['projection_id']}
    ck(local_call('sync')['signed_sync'],'actual_signed_Local_sync_and_auth_projection')
    # Non-browser HTTP client uses the issued cookie only over loopback. Cookie policy unchanged.
    st,raw,headers=request('/staff/login',{'installation_id':identity['installation_id'],'username':'c21-fixture-admin','password':'synthetic-qa-admin-not-real'},form=True)
    ck(st==303 and 'sokna_staff=' in headers.get('Set-Cookie',''),'actual_Public_staff_login_with_Local_credentials')
    cookie=headers['Set-Cookie'].split(';',1)[0]
    def model():
        st,data=api('/api/staff/read?'+urllib.parse.urlencode({'model':'notifications',**expected}),cookie=cookie)
        ck(st==200 and isinstance(data.get('payload'),dict),'signed_in_Public_notifications_model')
        return data['payload']
    ck(model()['push']['binding_ready'],'actual_public_binding_projection')
    def envelope(kind,payload):
        now=datetime.datetime.now(datetime.timezone.utc)
        return dict(request_id='push-'+uuid.uuid4().hex,kind=kind,created_at=now.isoformat(),expires_at=(now+datetime.timedelta(seconds=180)).isoformat(),payload=payload,**expected)
    def post(e):return api('/api/staff/realtime',e,cookie)
    def result(e):return api('/api/staff/realtime/result?'+urllib.parse.urlencode({'request_id':e['request_id'],**expected}),cookie=cookie)
    def finish(e,label):
        for i in range(7):
            v=local_call('exchange');st,q=result(e)
            if st==200 and q.get('terminal'):
                ck(q['request_id']==e['request_id'] and q['state']=='committed',label+'_real_Local_commit')
                vis=q.get('visibility',{})
                receipt.setdefault('visibility_observed',{})[label]={'state':vis.get('state'),'requirements':[{k:x.get(k) for k in ('model_key','required_sequence','current_sequence','satisfied')} for x in vis.get('requirements',[])],'exchange':v};save()
                if vis.get('visible') is True:
                    ck(True,label+'_actual_projection_visible');return q
                # Exercise the normal periodic publisher for durable pending rows, not
                # new invalidations, not a cursor override, and not a fabricated ACK.
                periodic=local_call('periodic')
                receipt['visibility_observed'][label]['periodic']=periodic;save()
                st,q=result(e)
                if st==200 and q.get('state')=='committed' and q.get('visibility',{}).get('visible') is True:
                    ck(True,label+'_actual_projection_visible_after_periodic');return q
            time.sleep(.5)
        raise RuntimeError(label+'_projection_or_commit_not_visible')
    pref=envelope('notification.preferences.save',dict(in_app_enabled=True,push_enabled=True,push_operations_enabled=True,push_management_enabled=True))
    st,d=post(pref);ck(st==202 and d['state']=='queued','preferences_real_Public_enqueue');finish(pref,'preferences')
    sub=envelope('notification.push.subscribe',{'subscription':{'endpoint':'https://endpoint.invalid/c44-disposable','keys':{'p256dh':'fixture-not-real','auth':'fixture-not-real'}}})
    st,d=post(sub);ck(st==202 and d['state']=='queued','registration_real_Public_enqueue')
    st,d=post(sub);ck(st==200 and d['deduplicated'] is True,'same_request_before_Local_execution')
    finish(sub,'register')
    owner=local_call('owner');ck(owner['owned'] and owner['active']==1 and len(owner['generation'])==32,'actual_HN3_owner_generation')
    st,d=post(sub);ck(st==200 and d['state']=='committed' and d['deduplicated'] is True,'same_ID_after_actual_Local_commit')
    ck(local_call('owner')==owner,'replay_no_second_registration_or_generation')
    hh=H(b'https://endpoint.invalid/c44-disposable');p=model()['push']
    ck(any(x['endpoint_hash']==hh for x in p['subscriptions']),'actual_Local_projection_contains_registered_device')
    ck('fixture-not-real' not in json.dumps(p) and 'https://endpoint.invalid/c44-disposable' not in json.dumps(p),'subscription_secrets_not_projected')
    ck(local_call('queue')=={'queued':2,'duplicate':0},'actual_Local_two_channels_and_idempotent_event')
    (bridge/'c32-c44-pair-1.release').write_text('accept')
    v=local_call('send');ck(v['synthetic_bridge_accepted'] and v['device_display_unknown'] and v['inbox_rows']==1,'actual_HN3_worker_boundary_receipt')
    captured=json.loads((bridge/'c32-c44-pair-1.request').read_text());ck(captured['endpoints']==[hh] and 0<captured['ttl']<=300 and (bridge/'c32-c44-pair-1.response').read_text()=='accept','actual_verified_TLS_request_to_existing_synthetic_bridge')
    ck(local_call('publish')['published'],'actual_notification_projection_sync');ck(sum(x.get('title')=='c32-c44-pair' for x in model()['items'])==1,'one_actual_inapp_notification_visible_in_KC')
    unsub=envelope('notification.push.unsubscribe',{'endpoint':'https://endpoint.invalid/c44-disposable'});st,d=post(unsub);ck(st==202,'unsubscribe_real_Public_enqueue');finish(unsub,'unsubscribe')
    ck(not any(x['endpoint_hash']==hh for x in model()['push']['subscriptions']),'actual_unsubscribe_projection_visible')
    ck(local_call('after-unsubscribe')['owner_removed'] and len(list(bridge.glob('*.request')))==1,'actual_unsubscribe_no_further_bridge_delivery')
    ck(managed_same(local,lroot) and managed_same(public,proot),'all_exact_product_files_unchanged')
    receipt.update(status='PASS_EXACT_HN3_KC_REAL_SIGNED_RELAY_AND_SYNTHETIC_TLS_BOUNDARY_SCOPE',hn3_sha256=H(h),kc_clean_sha256=H(k),php_version=subprocess.check_output(['php','-r','echo PHP_VERSION;'],text=True),bridge_calls=1,actual_browser=False,field_delivery='NOT_RUN');receipt.pop('last_http_error',None);save();print(receipt['status'],len(receipt['checks']))
finally:
    save()
    for p in reversed(procs):
        if p.poll() is None:p.terminate()
        try:p.wait(timeout=5)
        except subprocess.TimeoutExpired:p.kill();p.wait()
