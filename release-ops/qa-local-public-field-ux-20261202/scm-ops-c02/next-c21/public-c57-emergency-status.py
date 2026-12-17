"""C57: exact KD product + presentation-only emergency state, direct JX origin."""
import os,pathlib,sys,json,subprocess
P=pathlib.Path;r=P(os.environ['RUNNER_TEMP']);here=P(__file__).parent
assert os.environ['GITHUB_ACTIONS']=='true' and os.environ['RUNNER_ENVIRONMENT']=='github-hosted'
sys.path.insert(0,str(here.parent.parent/'public-35jv-private-pair'))
sys.path.insert(0,str(here.parent.parent/'public-exact-ci'))
sys.path.insert(0,str(P('release-ops').resolve()))
from prepare_transition_origin import preservation_contract,b
H,J,T=b.H,b.J,b.TREE
def pin(p,h):
 raw=p.read_bytes();assert H(raw)==h,p.name;return raw
jx=pin(r/'jx/PUBLIC-35JX-CLEAN-QA-NOT-INSTALL.zip','080d62d0288afa345754bd891a0f356b437bf8839bd1c1949a2b7cebc5756cae')
cr=pin(r/'kd/PUBLIC-35KD-PREP-CLEAN-QA-NOT-INSTALL.zip','ba331122eada5935e374ddb878807bf36fdcd850e24f6cd833d3e9f4c0573422')
ur=pin(r/'kd/PUBLIC-35KD-DIRECT-JX-UPDATE-QA-NOT-INSTALL.zip','c5b88dc51d4a8a898a3bf3301dce7960649a0ce9fa083d5be54f7da188aaa098')
orig=b.readzip(jx);old=b.readzip(cr);uu=b.readzip(ur);m=json.loads(uu['manifest.json']);d=dict(old)
assert b.managed(old)=={n[8:]:v for n,v in uu.items() if n.startswith('payload/')}
assert T(b.managed(old))=='7bdaa2084725572e0dc1d05874bdaecae3013d67d3b41678dbd3256a45d4bad9'
origin={'version':orig['VERSION.txt'].decode().strip(),'managed_tree_sha256':T(b.managed(orig))}
assert origin=={'version':'3.0.0-g3.6-workspace.35jx-n06-correction-qa-20261207','managed_tree_sha256':'020ebe96301bb7a0367f082529fcdf220fe31723c2ba0c28f44f298484faa652'}
path='emergency-next.php'; assert H(old[path])=='6e575c738e9f5989f23c4703ba26cac4c1e2beb63020861a83aee728cd29cad7'
s=old[path].decode()
def change(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
# Stable entry remains unchanged and is accessible without ui=managed.
# Restrict the managed owner to the exact explicit route; preserve its auth.
change("if(is_string($reqPath)&&$reqPath!==''&&basename($reqPath)!=='emergency.php'){",
"""if(!is_string($reqPath)||basename($reqPath)!=='emergency.php'||($_GET['ui']??null)!=='managed'){""")
change("header('Location: '.$path,true,303);exit;","header('Location: '.$path.'?ui=managed',true,303);exit;")
assert s.count('action="?action=')==8
s=s.replace('action="?action=','action="?ui=managed&amp;action=')
# Derive presentation from the existing Routine snapshot and actual UI guards.
# An ID, commit, or previous backup receipt never proves present restore safety.
change("$canMutate=false; // legacy rollback/repair ALWAYS disabled under forward DB boundary.", """$canMutate=false; // legacy rollback/repair ALWAYS disabled under forward DB boundary.
    $stageReasons=[];
    if(!$forwardBridgeAvailable)$stageReasons[]='موتور به‌روزرسانی مشترک احراز نشده است.';
    if(!$dbReady)$stageReasons[]='اتصال دیتابیس برقرار نیست.';
    if($versionMismatch)$stageReasons[]='نسخه فایل‌ها و موتور متفاوت است.';
    if($releasePending)$stageReasons[]='آزادسازی نگهداری در انتظار تأیید مستقل است.';
    if($pending!==null)$stageReasons[]='فعال‌سازی قبلی در انتظار تأیید نهایی است.';
    if($unresolvedJournal)$stageReasons[]='عملیات قبلی ناتمام است.';
    if(!$routineTreeOkay)$stageReasons[]='تمامیت درخت فایل‌ها با مرجع معتبر احراز نشده است.';
    if(!$routineOwnerAligned)$stageReasons[]='نسخه فعال با دفتر وضعیت Routine هم‌خوان نیست.';
    if(($snap['emergency_state_reconciliation_pending']??false)===true)$stageReasons[]='تطبیق دفتر وضعیت Emergency و Routine ناتمام است.';
    $stageReady=$canStage&&$stageReasons===[];
    $fenced=is_array($snap['db_forward_fence']??null);
    $backupReceiptRecorded=is_array($snap['activation_journal']??null)&&($snap['activation_journal']['lab_db_backup_verified']??false)===true;
    $restoreHint=$fenced?'مرز تغییر دیتابیس ثبت شده؛ بازگشت کد قدیمی ممنوع است.':($lkgListed?'شناسه نقطه بازیابی ثبت شده؛ سلامت و امکان بازگردانی فعلی احراز نشده است.':'شناسه نقطه بازیابی معتبر در وضعیت فعلی ثبت نشده است.');
    $restoreHint.=' بازگشت قدیمی از این صفحه فعال نیست.';""")
change('<div class="status"><span class="caption">قابلیت بازگشت</span><strong><span class="pill warn">تأییدنشده</span></strong><small class="hint"><?=($lkgListed?\'شناسه بازیابی ثبت شده؛ سلامت و دیتابیس تأیید نشده\':\'نقطه بازیابی معتبر تأیید نشده\')?></small></div>',"""<div class="status" id="recovery-evidence"><span class="caption">نقطه بازیابی و امکان بازگردانی</span><strong><span class="pill warn"><?=($lkgListed?'نقطه ثبت‌شده':'نقطه ثبت نشده')?></span></strong><small class="hint"><?=g39_e($restoreHint)?></small><?php if($backupReceiptRecorded):?><small class="hint">رسید پشتیبان تراکنش ثبت شده؛ این رسید به‌تنهایی آزمون بازیابی نیست.</small><?php endif;?></div>
  <div class="status" id="forward-readiness"><span class="caption">آماده‌سازی بسته به‌روزرسانی</span><strong><span class="pill <?=($stageReady?'ok':'warn')?>"><?=($stageReady?'کنترل اولیه برقرار':'متوقف')?></span></strong><small class="hint"><?=($stageReady?'امکان بررسی ZIP؛ مجوز نصب یا اثبات پشتیبان نیست.':g39_e(implode(' ', $stageReasons)))?></small></div>""")
change("یک ZIP را بررسی کنید؛ نصب و بازگشت فقط وقتی فعال می‌شوند که کنترل‌های ایمنی کامل باشند.","یک ZIP را بررسی کنید؛ آماده‌سازی، فعال‌سازی، تأیید نهایی و بازگردانی مستقل چهار وضعیت جداگانه هستند.")
change('<div class="grid"><div>','<p class="hint"><a href="recovery.php">ورود به بازیابی مستقل و دریافت Diagnostics</a> · <a href="emergency.php">ورودی ثابت اضطراری</a></p><div class="grid"><div>')
# No enabling any action or removing any original check. Reconciliation is
# already blocked server-side; make the managed UI equally conservative.
assert s.count("($canStage?'':'disabled')")==2
s=s.replace("($canStage?'':'disabled')","($stageReady?'':'disabled')")
change("($canActivate?'':'disabled')","($canActivate&&$stageReady?'':'disabled')")
d[path]=s.encode()
route='.htaccess';s=old[route].decode()
a='# Internal managed Emergency page must only be reached from the immutable emergency.php bootstrap.'
assert s.count(a)==1
s=s.replace(a,"""# Explicit managed view of the existing Emergency controller. The bare URL
# remains the immutable independent entry, including every action.
RewriteCond %{QUERY_STRING} ^ui=managed(&action=(login|logout|stage|activate|commit|repair|rollback|kill_switch|takeover_offer|reenroll))?$
RewriteRule ^emergency\\.php$ emergency-next.php [END]
# Direct managed file remains prohibited, including alternate path spellings.""")
d[route]=s.encode()
# No changes to protected owners or printing behavior.
product_paths={path,route}
out=r/'c57-public';out.mkdir()
for name in product_paths:
 if name.endswith('.php'):
  tmp=r/'c57-emergency.php';tmp.write_bytes(d[name]);subprocess.run(['php8.3','-l',str(tmp)],check=True)
version='3.0.0-g3.6-workspace.35ke-emergency-status-20261217';rid='sokna-public-35ke-emergency-status-20261217'
assert len(version)<=64
d['VERSION.txt']=(version+'\n').encode()
k='src/Update/emergency-owner-v1.json';o=json.loads(d[k]);assert o['sha256']==H(d['src/Update/EmergencyOwnerCandidate.php']);o['release_version']=version;d[k]=J(o)
k='resources/release-identity-v1.json';i=json.loads(d[k]);ex=set(i['source']['digest_excludes']);tier='CONTROLLED_OPERATOR_FIELD_ACCEPTANCE_PENDING';i.update(version=version,release_set_id=rid,qualification={'tier':tier,'claim_rule':'QA only; exact native gates and separate controlled delivery required.'});i['baseline']['source_versions']=[origin['version']];i['source'].update(source_ref=os.environ['GITHUB_SHA'],managed_file_count=len(b.managed(d)),canonical_file_count=len(set(b.managed(d))-ex),canonical_tree_sha256=b.CANON(b.managed(d),ex));d[k]=J(i)
k='resources/build-provenance.json';v=json.loads(d[k]);v.update(version=version,release_set_id=rid,source_commit=os.environ['GITHUB_SHA'],classification=tier,scope='C57 managed emergency status and route only; direct exact JX origin; native acceptance pending',operator_warning='NOT INSTALL; exact native and controlled delivery receipt required.',installation_authorized=False,production_authorized=False,full_business_acceptance=False,installed_host_accepted=False,production_host_install_verified=False,target_host_install_verified=False,qualification_only=False,consolidated_source_sha256=i['source']['canonical_tree_sha256']);d[k]=J(v)
md=b.managed(d);protected={n:v for n,v in d.items() if b.stable(n)}
assert len(md)==264 and len(protected)==6 and b.CANON(md,ex)==i['source']['canonical_tree_sha256']
cid=json.loads(d.pop('tools/clean-install-identity-v1.json'));cid.update(version=version,managed_tree_sha256=T(md),files=b.rows(md),protected_files=b.rows(protected))
m.update(version=version,target_managed_tree_sha256=T(md),files=b.rows(md),compatibility={'supported_baselines':[origin]},qualification=tier)
m['provenance']={'build':'C57 exact KD emergency status; direct exact JX origin; existing builder','release_qualification':tier,'qualification_qa_run':'EXACT_FINAL_DELIVERY_RECEIPT_REQUIRED','installation_authorized':False,'production_host_qualified':False,'offline_qualified':False,'host_operator_note':v['operator_warning']}
stamp=(2026,12,17,0,0,0);clean=b.pack(d|{'tools/clean-install-identity-v1.json':J(cid)},stamp);update=b.pack({'manifest.json':J(m)}|{'payload/'+n:v for n,v in md.items()},stamp)
cl=b.readzip(clean);up=b.readzip(update);assert b.managed(cl)=={n[8:]:v for n,v in up.items() if n.startswith('payload/')}
changed=sorted(n for n in set(cl)|set(old) if cl.get(n)!=old.get(n));assert set(changed)==product_paths|{'VERSION.txt','tools/clean-install-identity-v1.json','src/Update/emergency-owner-v1.json','resources/release-identity-v1.json','resources/build-provenance.json'}
assert all(old[n]==cl[n] for n in old if b.stable(n) or b.recovery(n) or n.startswith('database/migrations/'))
op,tp=preservation_contract(orig,md);assert op==tp and len(op['migrations'])==13 and len(op['tables'])==28
name='PUBLIC-35KE-DIRECT-JX-UPDATE-QA-NOT-INSTALL.zip';cn='PUBLIC-35KE-EMERGENCY-CLEAN-QA-NOT-INSTALL.zip'
(out/name).write_bytes(update);(out/cn).write_bytes(clean)
rec=dict(status='EXACT_C57_KE_PAYLOAD_DIRECT_JX_ENVELOPE_QA_ONLY',component='public',source_commit=os.environ['GITHUB_SHA'],origin=origin,origin_zip_sha256=H(jx),origin_profile=op,target_profile=tp,target_tree_sha256=T(md),target_version=version,target_file=name,target_sha256=H(update),clean_file=cn,clean_sha256=H(clean),original_kd_update_sha256=H(ur),original_kd_clean_sha256=H(cr),changed_paths=changed,product_changes={p:{'before':H(old[p]),'after':H(d[p])} for p in sorted(product_paths)},protected_count=6,migration_count=13,production_authorized=False,delivery_authorized=False,native_acceptance='NOT_RUN')
(out/'source-receipt.json').write_bytes(J(rec))
contract=dict(schema='sokna-candidate-contract-v1',producer=dict(run_id='same_run',artifact='SCM-OPS-C57-KE-DIRECT-JX-EXACT-CANDIDATE'),component='public',source_authority=dict(approved_checkpoint='C57 exact KD emergency status correction; exact JX origin; native acceptance pending',source_sha256=i['source']['canonical_tree_sha256']),packages=[dict(file=name,sha256=H(update),kind='public-update',component='public',version=version),dict(file=cn,sha256=H(clean),kind='public-clean',component='public',version=version)],supporting_files=[dict(file='source-receipt.json',sha256=H((out/'source-receipt.json').read_bytes()))],production_authorized=False)
(out/'candidate-contract.json').write_bytes(J(contract))
print('PASS exact KE source scope, direct JX, immutable migrations and recovery; candidate only',H(update))
