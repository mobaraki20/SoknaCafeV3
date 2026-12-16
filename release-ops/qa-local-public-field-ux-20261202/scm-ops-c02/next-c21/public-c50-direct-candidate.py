"""C50: exact KC successor with direct JX origin; existing Public builder only."""
import os,pathlib,sys,json,subprocess,hashlib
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
cr=pin(r/'kc/PUBLIC-35KC-DEVICE-CLEAN-QA-NOT-INSTALL.zip','beb2a0de7377060d142b13e34836dbcb10e614f7e45a48ebf34426f0dc34941d')
ur=pin(r/'kc/PUBLIC-35KC-DEVICE-UPDATE-QA-NOT-INSTALL.zip','a4dec7a8251fa5a30f40d021bf1c3723fb5dfa522e045f07df7c005109b491bb')
orig=b.readzip(jx);old=b.readzip(cr);uu=b.readzip(ur);m=json.loads(uu['manifest.json']);d=dict(old)
assert b.managed(old)=={n[8:]:v for n,v in uu.items() if n.startswith('payload/')}
assert T(b.managed(old))=='a9baf698c90f71f5db5cf9dce28f823d0914b53fc3e70798b9f0e26ed83a6291'
origin={'version':orig['VERSION.txt'].decode().strip(),'managed_tree_sha256':T(b.managed(orig))}
assert origin=={'version':'3.0.0-g3.6-workspace.35jx-n06-correction-qa-20261207','managed_tree_sha256':'020ebe96301bb7a0367f082529fcdf220fe31723c2ba0c28f44f298484faa652'}
path='assets/staff-app/public-hall-transport.js'
assert H(old[path])=='01fd7a92fd162a2ffbf152358927abcadcdf8e4e7ab8494013411fd5065028a4'
s=old[path].decode()
def change(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
change('async function freshFinalizationClock(){','async function freshFinalizationClock(kind="table_draft.finalize_atomic"){')
change("const e=requestError('command_clock_unavailable','زمان معتبر سامانه دریافت نشد؛ سفارش ارسال نشده است. ارتباط را بررسی و دوباره اقدام کنید.');","const e=requestError('command_clock_unavailable',kind==='hall.order_reprint'?'زمان معتبر سامانه دریافت نشد؛ درخواست چاپ ارسال نشده است. ارتباط را بررسی و دوباره اقدام کنید.':'زمان معتبر سامانه دریافت نشد؛ سفارش ارسال نشده است. ارتباط را بررسی و دوباره اقدام کنید.');")
change('// Only new finalizations need this network read. Recheck the fence after\n // awaiting it: another click may have persisted the original intent meanwhile.\n const clockEpoch=kind===\'table_draft.finalize_atomic\'?await freshFinalizationClock():null;',"""// New preparation reprints also need a fresh authenticated clock.
 // Persisted requests keep their original identity and TTL during recovery.
 const freshReprint=kind==='hall.order_reprint'&&!pendingCommand(kind,payload).row;
 const clockEpoch=(kind==='table_draft.finalize_atomic'||freshReprint)?await freshFinalizationClock(kind):null;""")
change(' activeCommands.add(requestId);try{',""" if(kind==='hall.order_reprint'&&remembered.reused&&activeCommands.has(requestId)){const e=requestError('request_pending');e.request_id=requestId;e.unknown_outcome=true;e.blocked_before_send=true;throw e;}
 activeCommands.add(requestId);try{""")
# Preserve the original Local idempotency key even when the operator retries
# after an ambiguous response and the Hall UI supplies a new client request ID.
change("function pendingCommand(kind,payload){", """function preparationReprintResource(p){const scope=String(p?.scope||'round');if(scope==='all'&&Number(p?.session_id)>0&&Number(p?.table_id)>0)return 'all:'+Number(p.session_id)+':'+Number(p.table_id);if(scope==='round'&&Number(p?.order_id)>0)return 'round:'+Number(p.order_id);return '';}
function pendingPreparationReprint(p){const key=preparationReprintResource(p);return key?readLedger().find(row=>row.kind==='hall.order_reprint'&&row.prep_resource===key&&row.prep_payload)||null:null;}
function pendingCommand(kind,payload){""")
change("if(kind===reprintKind)row.settlement_id=", "if(kind==='hall.order_reprint')Object.assign(row,{prep_resource:preparationReprintResource(payload),prep_payload:JSON.parse(JSON.stringify(payload)),keep_until:Number.MAX_SAFE_INTEGER});if(kind===reprintKind)row.settlement_id=")
# Store the exact original payload in the ledger, and reuse it after the clock
# await as well (another click may have persisted the original meanwhile).
change(" const freshReprint=kind==='hall.order_reprint'&&!pendingCommand(kind,payload).row;", """ if(kind==='hall.order_reprint'){const pending=pendingPreparationReprint(payload);if(pending)payload=pending.prep_payload;}
 const freshReprint=kind==='hall.order_reprint'&&!pendingCommand(kind,payload).row;""")
change(" const remembered=rememberCommand(kind,payload,clockEpoch),record=", """ if(kind==='hall.order_reprint'){const pending=pendingPreparationReprint(payload);if(pending)payload=pending.prep_payload;}
 const remembered=rememberCommand(kind,payload,clockEpoch),record=""")
# Existing background result reconciliation (GET only) can resolve a reprint.
change("'settlement.discount_correction_abandon','settlement.account_preview_print','settlement.receipt_reprint'].includes(r.kind)", "'settlement.discount_correction_abandon','settlement.account_preview_print','settlement.receipt_reprint','hall.order_reprint'].includes(r.kind)")
d[path]=s.encode()
out=r/'c50-public';out.mkdir()
tmp=r/'c50-transport.js';tmp.write_bytes(d[path]);subprocess.run(['node','--check',str(tmp)],check=True)
version='3.0.0-g3.6-workspace.35kd-prep-reprint-20261216';rid='sokna-public-35kd-prep-reprint-20261216'
assert len(version)<=64
d['VERSION.txt']=(version+'\n').encode()
k='src/Update/emergency-owner-v1.json';o=json.loads(d[k]);assert o['sha256']==H(d['src/Update/EmergencyOwnerCandidate.php']);o['release_version']=version;d[k]=J(o)
k='resources/release-identity-v1.json';i=json.loads(d[k]);ex=set(i['source']['digest_excludes']);tier='CONTROLLED_OPERATOR_FIELD_ACCEPTANCE_PENDING';i.update(version=version,release_set_id=rid,qualification={'tier':tier,'claim_rule':'QA only; exact native gates and separate controlled delivery required.'});i['baseline']['source_versions']=[origin['version']];i['source'].update(source_ref=os.environ['GITHUB_SHA'],managed_file_count=len(b.managed(d)),canonical_file_count=len(set(b.managed(d))-ex),canonical_tree_sha256=b.CANON(b.managed(d),ex));d[k]=J(i)
k='resources/build-provenance.json';v=json.loads(d[k]);v.update(version=version,release_set_id=rid,source_commit=os.environ['GITHUB_SHA'],classification=tier,scope='C50 preparation reprint clock only; direct exact JX origin; native acceptance pending',operator_warning='NOT INSTALL; exact native and controlled delivery receipt required.',installation_authorized=False,production_authorized=False,full_business_acceptance=False,installed_host_accepted=False,production_host_install_verified=False,target_host_install_verified=False,qualification_only=False,consolidated_source_sha256=i['source']['canonical_tree_sha256']);d[k]=J(v)
md=b.managed(d);protected={n:v for n,v in d.items() if b.stable(n)}
assert len(md)==264 and len(protected)==6 and b.CANON(md,ex)==i['source']['canonical_tree_sha256']
cid=json.loads(d.pop('tools/clean-install-identity-v1.json'));cid.update(version=version,managed_tree_sha256=T(md),files=b.rows(md),protected_files=b.rows(protected))
m.update(version=version,target_managed_tree_sha256=T(md),files=b.rows(md),compatibility={'supported_baselines':[origin]},qualification=tier)
m['provenance']={'build':'C50 exact KC prep reprint fix; direct exact JX origin; existing builder','release_qualification':tier,'qualification_qa_run':'EXACT_FINAL_DELIVERY_RECEIPT_REQUIRED','installation_authorized':False,'production_host_qualified':False,'offline_qualified':False,'host_operator_note':v['operator_warning']}
stamp=(2026,12,16,0,0,0);clean=b.pack(d|{'tools/clean-install-identity-v1.json':J(cid)},stamp);update=b.pack({'manifest.json':J(m)}|{'payload/'+n:v for n,v in md.items()},stamp)
cl=b.readzip(clean);up=b.readzip(update);assert b.managed(cl)=={n[8:]:v for n,v in up.items() if n.startswith('payload/')}
changed=sorted(n for n in set(cl)|set(old) if cl.get(n)!=old.get(n));assert set(changed)=={path,'VERSION.txt','tools/clean-install-identity-v1.json','src/Update/emergency-owner-v1.json','resources/release-identity-v1.json','resources/build-provenance.json'}
assert all(old[n]==cl[n] for n in old if b.stable(n) or b.recovery(n) or n.startswith('database/migrations/'))
op,tp=preservation_contract(orig,md);assert op==tp and len(op['migrations'])==13 and len(op['tables'])==28
name='PUBLIC-35KD-DIRECT-JX-UPDATE-QA-NOT-INSTALL.zip';cn='PUBLIC-35KD-PREP-CLEAN-QA-NOT-INSTALL.zip'
(out/name).write_bytes(update);(out/cn).write_bytes(clean)
rec=dict(status='EXACT_C50_KD_PAYLOAD_DIRECT_JX_ENVELOPE_QA_ONLY',component='public',source_commit=os.environ['GITHUB_SHA'],origin=origin,origin_zip_sha256=H(jx),origin_profile=op,target_profile=tp,target_tree_sha256=T(md),target_version=version,target_file=name,target_sha256=H(update),clean_file=cn,clean_sha256=H(clean),original_kc_update_sha256=H(ur),original_kc_clean_sha256=H(cr),changed_paths=changed,product_changes={path:{'before':H(old[path]),'after':H(d[path])}},protected_count=6,migration_count=13,production_authorized=False,delivery_authorized=False,native_acceptance='NOT_RUN')
(out/'source-receipt.json').write_bytes(J(rec))
contract=dict(schema='sokna-candidate-contract-v1',producer=dict(run_id='same_run',artifact='SCM-OPS-C50-KD-DIRECT-JX-EXACT-CANDIDATE'),component='public',source_authority=dict(approved_checkpoint='C50 owner-authorized exact KC prep clock correction; exact JX origin; native acceptance pending',source_sha256=i['source']['canonical_tree_sha256']),packages=[dict(file=name,sha256=H(update),kind='public-update',component='public',version=version),dict(file=cn,sha256=H(clean),kind='public-clean',component='public',version=version)],supporting_files=[dict(file='source-receipt.json',sha256=H((out/'source-receipt.json').read_bytes()))],production_authorized=False)
(out/'candidate-contract.json').write_bytes(J(contract))
print('PASS exact KD source scope, direct JX, immutable migrations and recovery; candidate only',H(update))
