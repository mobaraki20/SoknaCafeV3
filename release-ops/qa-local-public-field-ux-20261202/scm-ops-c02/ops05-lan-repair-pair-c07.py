import pathlib,os,sys,subprocess,json,time,http.cookiejar,urllib.request,urllib.error
W=pathlib.Path(sys.argv[1]).resolve();assert os.environ.get('SOKNA_QA_DISPOSABLE')=='YES' and (W/'.disposable-gate').is_file()
P='http://127.0.0.1:18766';private=W/'paired-private';private.mkdir(mode=0o700)
cfg=json.loads(subprocess.check_output(['php','-r','$c=require $argv[1];echo json_encode(["installation_id"=>$c["installation"]["id"],"shared_secret"=>$c["public"]["shared_secret"]]);',str(W/'config.php')]))
opener=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def req(path,body=None):
 data=None if body is None else json.dumps(body).encode()
 q=urllib.request.Request(P+path,data=data,headers={'Content-Type':'application/json'})
 try:
  with opener.open(q,timeout=30) as r:return r.status,r.read()
 except urllib.error.HTTPError as e:return e.code,e.read()
def api(action,body=None):
 code,raw=req('/setup/api.php?action='+action,body);return code,json.loads(raw)
for i in range(50):
 try:
  if req('/__sokna_route_probe__')[0]==204:break
 except OSError:pass
 time.sleep(.2)
else:raise RuntimeError('router')
code,s=api('status');assert code==200 and s['success'] and not s['setup']['installed']
body=dict(csrf=s['csrf'],storage_dir=str(private),db=dict(host='127.0.0.1',port='3306',name='sokna_c07_exact_public',user='root',password=os.environ['QA_DB_PASSWORD']),create_database=True,routing_probe_ok=True,owner_password='DisposableOwnerQA-123',emergency_password='DisposableEmergencyQA-123');body['db']['pass']=body['db'].pop('password')
code,x=api('install',body);assert code==200 and x['success'] and x['installed'] and x['owner_initialized'] and not x['paired'],(code,{k:x.get(k) for k in ('success','code','error','installed','owner_initialized','paired')})
pair=dict(cfg,display_name='C07 isolated LAN',pairing_code=x['pairing_code']);code,y=api('pair',pair);assert code==200 and y['paired'] and y['authority_epoch']==1
code,_=api('pair',pair);assert code==409
print('PASS exact Public native setup and real pairing with Local installation identity; replay refused')
