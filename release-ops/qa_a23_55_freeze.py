"""Reproduce the exact A23-55 source from pinned A23-54; QA only."""
import pathlib,zipfile,io,json,hashlib,difflib,sys,os
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest();J=lambda d:(json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode()
assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('SOKNA_QA_DISPOSABLE')=='YES'
parent=P(sys.argv[1]).read_bytes();work=P(sys.argv[2]);out=P(sys.argv[3]);out.mkdir(parents=True,exist_ok=True)
assert H(parent)=='5dd121c72b9a4efcabc4235d6dd752eab34f6780299fcf5b914ee1690d34bc4c'
with zipfile.ZipFile(io.BytesIO(parent)) as z:
 assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
 assert all(not P(n).is_absolute() and '..' not in P(n).parts for n in z.namelist())
 old={n:z.read(n) for n in z.namelist()}
new={k:v for k,v in old.items() if k.startswith('source/')}
def once(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b)
n='source/public/src/Http/PublicHttpKernel.php';s=old[n].decode()
a="            if ($method === 'POST' && $path === '/api/staff/realtime') {"
s=once(s,a,"""            // Fresh authenticated clock for NEW staff finalization intents. It
            // never creates a command, extends an old deadline or claims a receipt.
            if ($method === 'GET' && $path === '/api/staff/realtime/clock') {
                $session=$this->core->publicSessions()->resolve($this->sessionToken($headers));
                if(!is_array($session))return $this->json(['status'=>401,'body'=>['ok'=>false,'error'=>'unauthorized']]);
                $nonce=(string)($query['nonce']??'');
                if(!preg_match('/^[A-Za-z0-9._:-]{8,96}$/D',$nonce))return $this->json(['status'=>400,'body'=>['ok'=>false,'error'=>'invalid_clock_nonce']]);
                return $this->json(['status'=>200,'body'=>['ok'=>true,'nonce'=>$nonce,'projection_id'=>(string)$session['projection_id'],'server_time'=>gmdate('c')]]);
            }
"""+a);new[n]=s.encode()
n='source/public/assets/staff-app/public-hall-transport.js';s=old[n].decode()
s=once(s,"function rememberCommand(kind,payload){","function rememberCommand(kind,payload,clockEpoch=null){")
s=once(s,"created_at:now(),expires_at:later(180),keep_until:","created_at:clockEpoch===null?now():new Date(clockEpoch).toISOString(),expires_at:clockEpoch===null?later(180):new Date(clockEpoch+180000).toISOString(),keep_until:")
a="async function realtime(kind,payload={}){"
s=once(s,a,r"""// The page's canonical display clock can lag after sleep or cached bootstrap.
// Fetch an authenticated fresh instant before minting a NEW finalize envelope.
// Never restamp a persisted request: both routes hash the original timestamps.
async function freshFinalizationClock(){
 const parse=v=>typeof v==='string'&&/(?:Z|[+-]\d{2}:?\d{2})$/i.test(v)?Date.parse(v):NaN;
 if(!OFFLINE_LAN_BOOTSTRAP){
  const nonce=uid('clock');
  try{const j=await json(u('/api/staff/realtime/clock')+'?nonce='+encodeURIComponent(nonce),{timeoutMs:2500});const t=parse(j.server_time);if(j.nonce===nonce&&j.projection_id===actorScope&&Number.isFinite(t))return t;}catch{}
 }
 if(lanConfigured()){
  try{const j=await lanJson('health',{timeoutMs:1200});const t=parse(j.server_time);if(j.mode==='local_lan'&&j.projection_id===actorScope&&Number.isFinite(t))return t;}catch{}
 }
 const e=requestError('command_clock_unavailable','زمان معتبر سامانه دریافت نشد؛ سفارش ارسال نشده است. ارتباط را بررسی و دوباره اقدام کنید.');e.blocked_before_send=true;throw e;
}
"""+a)
s=once(s," // Do not persist a phantom command when no public or LAN write route can accept it.\n const remembered=rememberCommand(kind,payload),",""" // Only new finalizations need this network read. Recheck the fence after
 // awaiting it: another click may have persisted the original intent meanwhile.
 const clockEpoch=kind==='table_draft.finalize_atomic'?await freshFinalizationClock():null;
 if(kind==='table_draft.finalize_atomic'&&pendingFinalizationForTable(payload?.table_id)){
  const e=requestError('request_pending');e.blocked_before_send=true;e.unknown_outcome=true;throw e;
 }
 // Do not persist a phantom command when no public or LAN write route can accept it.
 const remembered=rememberCommand(kind,payload,clockEpoch),""");new[n]=s.encode()
changes={k.removeprefix('source/'):{'before':H(old[k]),'after':H(v)} for k,v in new.items() if old[k]!=v}
assert changes=={'public/assets/staff-app/public-hall-transport.js':{'before':'e18c51fda5b39691be3fbd9ba73be96c7006140ddd508bebbe340465cd099eaf','after':'6492b09fc3d3b8b582cb784a4bdee73ea9ea14aefe4c1c2e76ab39ffb515d3f6'},'public/src/Http/PublicHttpKernel.php':{'before':'afd21c4ab267ebe72a7783cb507fef7df4abcb2bef016392ed2cc58f3607c15c','after':'f51f2cb6ec450b71a5e7ac88b7ca5638585d2dd6c3de3d0dac60b3beb62300cc'}}
patch=''.join(''.join(difflib.unified_diff(old['source/'+n].decode().splitlines(True),new['source/'+n].decode().splitlines(True),fromfile='a/'+n,tofile='b/'+n)) for n in sorted(changes)).encode()
assert H(patch)=='85c0b623f9618c8efdb84eccf4ce23c47d61167a111f308a9edbd4c155fa008d'
om=json.loads(old['candidate-manifest.json']);c=om['changed_or_added_relative_to_a21'].copy()
for n,d in changes.items():
 assert c[n]['after']==d['before'];c[n]={'before':c[n]['before'],'after':d['after']}
assert len(c)==37 and len(new)==886
for n,d in c.items():assert H(new['source/'+n])==d['after'],n
assert sum(k.startswith('source/local/') and new[k]==v for k,v in old.items())==627
manifest={'stage':'A23-55','status':'QA_SOURCE_ONLY_NOT_INSTALLABLE','scope':'A23-54 plus fresh authenticated clock for NEW staff finalization intents; two Public files only; original persisted envelopes immutable; exact browser/backend and factory acceptance pending','parent_archive_sha256':H(parent),'base_archive_sha256':om['base_archive_sha256'],'base_count':884,'candidate_count':886,'parent_delta':changes,'changed_or_added_relative_to_a21':c,'incremental_patch_sha256':H(patch),'parent_metadata_sha256':H(old['candidate-manifest.json']),'parent_product_files_unchanged':884,'local_files':627,'public_files':259,'local_migrations':93,'public_migrations':13,'qa_evidence':{'targeted_vm_clock_cases':10,'actual_backend_pending':True,'field_cause_unverified':True},'integrated_new_package_qa':False,'factory_accepted':False,'production_authorized':False,'delivery_authorized':False}
new.update({'candidate-manifest.json':J(manifest),'README-DO-NOT-INSTALL-FA.txt':'سورس A23-55 فقط برای QA؛ اصلاح ساعت مهلت ثبت سفارش Public. نصب و تحویل مجاز نیست؛ پذیرش یکپارچه و کارخانه باقی است.\n'.encode()})
def pack(d):
 b=io.BytesIO()
 with zipfile.ZipFile(b,'w') as z:
  for n,v in sorted(d.items()):
   i=zipfile.ZipInfo(n,(2026,12,1,0,0,0));i.create_system=3;i.external_attr=0o100644<<16;i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,v,compresslevel=9)
 return b.getvalue()
raw=pack(new);assert raw==pack(dict(reversed(list(new.items()))));assert H(raw)=='d516163f3092f8f2cca25befbf8a4e83f55eebc0def862a05311ada0bf92f5b5',H(raw)
(out/'SOKNA-A23-55-CUMULATIVE-SOURCE-QA-ONLY.zip').write_bytes(raw)
(out/'A23-55-PUBLIC-FINALIZATION-CLOCK-QA.patch').write_bytes(patch)
with zipfile.ZipFile(io.BytesIO(raw)) as z:
 assert z.testzip() is None and {n:z.read(n) for n in z.namelist()}==new
 z.extractall(work)
print('PASS exact A23-55 source',H(raw),'37 cumulative paths, 627 Local unchanged')
