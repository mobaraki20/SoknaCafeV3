"""C05 adapt existing CC52 controlled Public metadata handoff. No product rebuild.
The QA factory retains its original fail-closed meaning; a separately joined exact
native receipt is required before controlled owner delivery. No live authorization."""
import json,hashlib,pathlib,sys,os
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest()
r=P(os.environ['RUNNER_TEMP'])
sys.path.insert(0,str(P('release-ops').resolve()))
sys.path.insert(0,str(P('release-ops/qa-local-public-field-ux-20261202/public-exact-ci').resolve()))
from prepare_transition_origin import preservation_contract,b
CN='PUBLIC-35JY-SCM-OPS-C03-CLEAN-QA-NOT-INSTALL.zip';UN='PUBLIC-35JY-SCM-OPS-C03-UPDATE-QA-NOT-INSTALL.zip';ON='PUBLIC-35JX-CLEAN-QA-NOT-INSTALL.zip'
C='d642343d499305c01dc1a09eb34f4592575a43f73c239f89400964a649c20456';U='ae88fb5a074638482b52160b4b941c360453ccecf773f65c7bab5322c3370c1a';O='080d62d0288afa345754bd891a0f356b437bf8839bd1c1949a2b7cebc5756cae'
def load(p,h):
 raw=p.read_bytes();assert H(raw)==h,p.name
 return b.readzip(raw)
old=load(r/'origin-original'/ON,O);cl=load(r/'original'/CN,C);up=load(r/'original'/UN,U)
gate=(r/'prior-gate/release-decision.json').read_bytes();assert H(gate)=='7d3e7bcbeb123d494a1762ef2fa9213740443309d5b4343b8689c8d310e32b3f'
g=json.loads(gate);assert g['factory_validated_same_zip'] and not g['production_authorized'] and not g['operator_package_created'] and set(g['candidate_zip_sha256'])=={C,U}
pins={'clean':'322d509d91e47dfcdf5cb0f33d577e33f33f643478c63e3ec4df01a9dddaa92f','routine':'c0d1940d4667f111797a3bd361820b8d271aa85d1c28fc32dbb5ce3cc2ea376e','emergency':'f2066ce24fe0ca60e1fb71160a2e37c246cc3aa852768e5e51b1376f80c2b0d0'}
m=json.loads(up['manifest.json']);d=dict(cl);cid=json.loads(d.pop('tools/clean-install-identity-v1.json'))
p=b.managed(d);o=b.managed(old)
assert p=={n[8:]:v for n,v in up.items() if n.startswith('payload/')}
assert b.TREE(p)==m['target_managed_tree_sha256']==cid['managed_tree_sha256']=='f973e4dc5f62f50821b5d0a28a4d8b7e4ab55257fcd659a932b0e7a159e6a727'
origin={'version':old['VERSION.txt'].decode().strip(),'managed_tree_sha256':b.TREE(o)}
assert m['compatibility']['supported_baselines']==[origin] and origin['managed_tree_sha256']=='020ebe96301bb7a0367f082529fcdf220fe31723c2ba0c28f44f298484faa652'
assert m['qualification']=='QA_ONLY_NOT_INSTALL'
op,tp=preservation_contract(old,p);assert op==tp and len(op['migrations'])==13
for route,digest in pins.items():
 raw=(r/'prior-native'/route/('clean-acceptance.json' if route=='clean' else 'transition-receipt.json')).read_bytes();assert H(raw)==digest
 x=json.loads(raw);assert not x['production_authorized']
 if route=='clean':
  assert x['sha256']==C and x['managed_tree']==b.TREE(p) and x['migrations']==13 and x['pairing'] and x['all_zip_files_unchanged'] and x['exclusive_lease_admission']
 else:
  assert x['route']==route and x['target_sha256']==U and x['origin']==origin and x['target_tree_sha256']==b.TREE(p) and x['tables_restored']==28
  assert all(x[k] for k in ('automatic_guarded_owner_backup_restore','business_tables_preserved','restart_before_commit','exact_update_committed','guarded_origin_backup_required'))
rows=json.loads(P('release-ops/qa-local-public-field-ux-20261202/scm-ops-c02/source-manifest.json').read_bytes())['files'];rows=[v for v in rows if v['group']=='jx'];assert len(rows)==11
for row in rows:
 n=row['path'];assert H(o[n])==row['baseline_sha256'] and H(p[n])==row['target_sha256'],n
meta={'VERSION.txt','src/Update/emergency-owner-v1.json','resources/release-identity-v1.json','resources/build-provenance.json','resources/SHARED_STAFF_UI_MANIFEST.json'}
assert {n for n in o.keys()|p.keys() if o.get(n)!=p.get(n)}=={v['path'] for v in rows}|meta
protected={n:v for n,v in d.items() if b.stable(n)}
assert len(protected)==6 and protected=={n:v for n,v in old.items() if b.stable(n)}
assert all(d[n]==v for n,v in old.items() if b.recovery(n))
# Existing CC52 procedure uses controlled tier and separate final receipt.
# Keep version, owner, canonical source identity, recovery and all code exact.
tier='CONTROLLED_OPERATOR_FIELD_ACCEPTANCE_PENDING';v=m['version'];before=dict(d)
k='resources/release-identity-v1.json';i=json.loads(d[k]);ex=set(i['source']['digest_excludes']);canon=b.CANON(p,ex)
assert i['source']['canonical_tree_sha256']==canon
i['qualification']={'tier':tier,'claim_rule':'Controlled owner delivery requires separate exact final receipt and target-host preflight. No field or production authorization embedded.'};d[k]=b.J(i)
k='resources/build-provenance.json';pr=json.loads(d[k]);pr.update(classification=tier,scope='C04 exact source/native acceptance preserved; C05 controlled envelope requires exact final receipt',operator_warning='INSTALL ONLY with matching C05 controlled-owner delivery receipt, fresh backup and successful target preflight, separate owner authorization for live host; otherwise NOT INSTALL.',qualification_only=False,installation_authorized=False,production_authorized=False,full_business_acceptance=False,installed_host_accepted=False,production_host_install_verified=False,target_host_install_verified=False);d[k]=b.J(pr)
assert {n for n in d if d[n]!=before[n]}=={'resources/release-identity-v1.json','resources/build-provenance.json'}
target=b.managed(d);tree=b.TREE(target);assert b.CANON(target,ex)==canon
assert {n:v for n,v in d.items() if b.stable(n) or b.recovery(n) or n.startswith('database/migrations/')}=={n:v for n,v in before.items() if b.stable(n) or b.recovery(n) or n.startswith('database/migrations/')}
cid.update(managed_tree_sha256=tree,files=b.rows(target))
m.update(target_managed_tree_sha256=tree,files=b.rows(target),qualification=tier)
m['provenance']={'build':'C05 metadata-only controlled candidate, CC52 existing handoff policy','release_qualification':tier,'qualification_qa_run':'EXACT_FINAL_DELIVERY_RECEIPT_REQUIRED','installation_authorized':False,'production_host_qualified':False,'offline_qualified':False,'host_operator_note':pr['operator_warning']}
cn='PUBLIC-35JY-CONTROLLED-CLEAN.zip';un='PUBLIC-35JY-CONTROLLED-UPDATE.zip'
cr=b.pack(d|{'tools/clean-install-identity-v1.json':b.J(cid)},(2026,12,12,0,0,0));ur=b.pack({'manifest.json':b.J(m)}|{'payload/'+n:v for n,v in target.items()},(2026,12,12,0,0,0))
assert b.managed(b.readzip(cr))=={n[8:]:v for n,v in b.readzip(ur).items() if n.startswith('payload/')}
out=r/'controlled';out.mkdir()
packages=[]
for name,raw,kind in [(un,ur,'public-update'),(cn,cr,'public-clean')]:
 (out/name).write_bytes(raw);packages.append(dict(file=name,sha256=H(raw),kind=kind,component='public',version=v))
rec=dict(status='CONTROLLED_CANDIDATE_PREPARATION_ONLY',component='public',version=v,origin=origin,origin_zip_sha256=O,source_tree=b.TREE(p),target_tree=tree,canonical_tree=canon,canonical_unchanged=True,product_bytes_unchanged=True,metadata_changed=['resources/release-identity-v1.json','resources/build-provenance.json','tools/clean-install-identity-v1.json','manifest.json'],original_clean_sha256=C,original_update_sha256=U,clean_sha256=H(cr),update_sha256=H(ur),packages=packages,prior_factory_sha256=H(gate),prior_native_receipts=pins,source_scope='C03 11 exact reviewed product files; C04 native and source evidence; controlled only',production_authorized=False,delivery_authorized=False)
(out/'source-receipt.json').write_bytes(b.J(rec))
contract={'schema':'sokna-candidate-contract-v1','producer':{'run_id':'same_run','artifact':'SCM-OPS-C05-JY-CONTROLLED-CANDIDATE-PENDING-RECEIPT'},'component':'public','source_authority':{'approved_checkpoint':'C03 exact Public source, C04 independently reviewed lab; C05 bounded controlled delivery only','source_sha256':b.TREE(p)},'packages':packages,'supporting_files':[{'file':'source-receipt.json','sha256':H((out/'source-receipt.json').read_bytes())}],'production_authorized':False}
(out/'candidate-contract.json').write_bytes(b.J(contract))
print('PASS exact original C03 pair, C04 source/native receipts, metadata-only CC52 controlled candidate',H(cr),H(ur),tree,flush=True)
