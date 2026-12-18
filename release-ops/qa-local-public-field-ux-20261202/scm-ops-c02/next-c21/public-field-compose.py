"""Extend exact KE through existing QA builder. Never authorize installation."""
import os,pathlib,sys,json,subprocess,hashlib,copy
P=pathlib.Path;r=P(os.environ['RUNNER_TEMP']);here=P(__file__).parent
assert os.environ['GITHUB_ACTIONS']=='true' and os.environ['RUNNER_ENVIRONMENT']=='github-hosted'
sys.path.insert(0,str(here.parent.parent/'public-35jv-private-pair'));sys.path.insert(0,str(here.parent.parent/'public-exact-ci'));sys.path.insert(0,str(P('release-ops').resolve()))
from prepare_transition_origin import preservation_contract,b
from audit import audit
H,J,T=b.H,b.J,b.TREE
def pin(p,h):
 raw=p.read_bytes();assert H(raw)==h,p.name;return raw
jx=pin(r/'jx/PUBLIC-35JX-CLEAN-QA-NOT-INSTALL.zip','080d62d0288afa345754bd891a0f356b437bf8839bd1c1949a2b7cebc5756cae')
requested=os.getenv('QA_FIELD_SUCCESSOR')
next_b=requested=='36B'
next_c=requested=='36C'
if next_c:
 cr=pin(r/'ke/PUBLIC-36B-FIELD-CLEAN-QA-NOT-INSTALL.zip','67f3ae388b2a1ce1a950d04b9388af198ce8490869fc70e4394074645a69873c')
 ur=pin(r/'ke/PUBLIC-36B-DIRECT-JX-UPDATE-QA-NOT-INSTALL.zip','6fe8d723c1cdc52567b5baa70c306b8bc384ec168f2bd4b0dfa4ea7b3d15f56f')
elif next_b:
 cr=pin(r/'ke/PUBLIC-36A-FIELD-CLEAN-QA-NOT-INSTALL.zip','05f65315f9fbb23ac57930dc6861d7afcb50d9eea7245b65b4999fcb6d11f063')
 ur=pin(r/'ke/PUBLIC-36A-DIRECT-JX-UPDATE-QA-NOT-INSTALL.zip','8118b1a0686bc5f83ee332bfecfedd4667a4aac7f96628d4de1d90eee7bd8ec6')
elif requested=='36A':
 cr=pin(r/'ke/PUBLIC-35KF-FIELD-CLEAN-QA-NOT-INSTALL.zip','e867414c079ae3c4a59785d19295f9addb2d54a8a3f126e6fa78a99e40030e8c')
 ur=pin(r/'ke/PUBLIC-35KF-DIRECT-JX-UPDATE-QA-NOT-INSTALL.zip','7509c2a75a669d8aab59ae718aaf238cb2fe399b7a2531da26e8027e7fed1cc1')
else:
 cr=pin(r/'ke/PUBLIC-35KE-EMERGENCY-CLEAN-QA-NOT-INSTALL.zip','566f332a6bb980c9fa1a37df0c25d440ae3c1e7610f4497aa95baef7af7763ba')
 ur=pin(r/'ke/PUBLIC-35KE-DIRECT-JX-UPDATE-QA-NOT-INSTALL.zip','b389616868fbe76cd8f998d368f45652c185074edc92cb3bf665e43f09ba352b')
orig=b.readzip(jx);old=b.readzip(cr);uu=b.readzip(ur);m=json.loads(uu['manifest.json']);d=dict(old)
assert b.managed(old)=={n[8:]:v for n,v in uu.items() if n.startswith('payload/')}
origin={'version':orig['VERSION.txt'].decode().strip(),'managed_tree_sha256':T(b.managed(orig))}
assert origin=={'version':'3.0.0-g3.6-workspace.35jx-n06-correction-qa-20261207','managed_tree_sha256':'020ebe96301bb7a0367f082529fcdf220fe31723c2ba0c28f44f298484faa652'}
successor=os.getenv('QA_FIELD_SUCCESSOR')=='36A'
changes=json.loads((here/('public-c72-cont-delta.json' if next_c else 'public-c70-delta.json' if next_b else 'public-c68-delta.json' if successor else 'public-field-delta.json')).read_text())
assert changes['base_sha256']==H(cr)
root=r/'field-product-source';root.mkdir()
for n,data in old.items():
 path=root/n;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
patch=r/'field-product.patch'
if not successor:patch.write_text(changes['patch'])
for n,row in changes['files'].items():
 assert not n.startswith('/') and '..' not in P(n).parts and not b.stable(n) and not b.recovery(n) and not n.startswith('database/migrations/')
 assert (H(old[n]) if n in old else None)==row['before'],n
if successor:
 from public_c68_delta import apply_c68
 apply_c68(root)
else:
 subprocess.run(['git','apply','--check',str(patch)],cwd=root,check=True)
 subprocess.run(['git','apply',str(patch)],cwd=root,check=True)
for n,row in changes['files'].items():
 d[n]=(root/n).read_bytes();assert H(d[n])==row['after'],n
 if n.endswith('.php'):subprocess.run(['php','-l',str(root/n)],check=True)
 if n.endswith('.js'):subprocess.run(['node','--check',str(root/n)],check=True)
assert set(d)==set(old)|set(changes['files'])
assert all(old[n]==d[n] for n in old if b.stable(n) or b.recovery(n) or n.startswith('database/migrations/'))
version='3.0.0-g3.6-workspace.36c' if next_c else '3.0.0-g3.6-workspace.36b' if next_b else '3.0.0-g3.6-workspace.36a' if successor else '3.0.0-g3.6-workspace.35kf-field-reports-20261218'
rid='sokna-public-36c-c72' if next_c else 'sokna-public-36b-c70' if next_b else 'sokna-public-36a-c69' if successor else 'sokna-public-35kf-field-reports-20261218';assert len(version)<=64
label='36C' if next_c else '36B' if next_b else '36A' if successor else '35KF'
if next_c or next_b or successor:
 registry=json.loads(P('release-ops/version-registry.json').read_text())
 assert not any(str(row.get('short_code','')).lower()==label.lower() for field in ('observed','released','rejected') for row in registry.get(field,[])), 'VERSION_ALREADY_REGISTERED'
d['VERSION.txt']=(version+'\n').encode()
k='src/Update/emergency-owner-v1.json';o=json.loads(d[k]);assert o['sha256']==H(d['src/Update/EmergencyOwnerCandidate.php']);o['release_version']=version;d[k]=J(o)
k='resources/release-identity-v1.json';i=json.loads(d[k]);ex=set(i['source']['digest_excludes']);tier='CONTROLLED_OPERATOR_FIELD_ACCEPTANCE_PENDING';i.update(version=version,release_set_id=rid,qualification={'tier':tier,'claim_rule':'QA only; exact native gates and separate controlled delivery required.'});i['baseline']['source_versions']=[origin['version']];i['source'].update(source_ref=os.environ['GITHUB_SHA'],managed_file_count=len(b.managed(d)),canonical_file_count=len(set(b.managed(d))-ex),canonical_tree_sha256=b.CANON(b.managed(d),ex));d[k]=J(i)
k='resources/build-provenance.json';v=json.loads(d[k]);v.update(version=version,release_set_id=rid,source_commit=os.environ['GITHUB_SHA'],classification=tier,scope=('Cumulative C71/C72 F02-F05/F08/F10 source on 36B; direct JX; native acceptance pending' if next_c else 'Field F02/F03/F10 exact C70 delta on 36A, direct JX, native acceptance pending' if next_b else 'Field F02/F08 C68 exact delta on KF, direct JX, native acceptance pending' if successor else 'Field F03/F05/F08 limited changes, direct JX, native acceptance pending'),operator_warning='NOT INSTALL; exact native and controlled delivery receipt required.',installation_authorized=False,production_authorized=False,full_business_acceptance=False,installed_host_accepted=False,production_host_install_verified=False,target_host_install_verified=False,qualification_only=False,consolidated_source_sha256=i['source']['canonical_tree_sha256']);d[k]=J(v)
md=b.managed(d);protected={n:v for n,v in d.items() if b.stable(n)}
assert len(protected)==6 and b.CANON(md,ex)==i['source']['canonical_tree_sha256']
cid=json.loads(d.pop('tools/clean-install-identity-v1.json'));cid.update(version=version,managed_tree_sha256=T(md),files=b.rows(md),protected_files=b.rows(protected))
m.update(version=version,target_managed_tree_sha256=T(md),files=b.rows(md),compatibility={'supported_baselines':[origin]},qualification=tier)
m['provenance']={'build':('Cumulative exact 36B successor; direct JX origin; existing builder' if next_c else 'Field exact 36A successor; direct JX origin; existing builder' if next_b else 'Field exact KF successor; direct JX origin; existing builder' if successor else 'Field exact KE successor; direct JX origin; existing builder'),'release_qualification':tier,'qualification_qa_run':'EXACT_FINAL_DELIVERY_RECEIPT_REQUIRED','installation_authorized':False,'production_host_qualified':False,'offline_qualified':False,'host_operator_note':v['operator_warning']}
stamp=(2026,12,18,0,0,0);clean=b.pack(d|{'tools/clean-install-identity-v1.json':J(cid)},stamp);update=b.pack({'manifest.json':J(m)}|{'payload/'+n:v for n,v in md.items()},stamp)
cl=b.readzip(clean);up=b.readzip(update);assert b.managed(cl)=={n[8:]:v for n,v in up.items() if n.startswith('payload/')}
changed=sorted(n for n in set(cl)|set(old) if cl.get(n)!=old.get(n));assert set(changed)==set(changes['files'])|{'VERSION.txt','tools/clean-install-identity-v1.json','src/Update/emergency-owner-v1.json','resources/release-identity-v1.json','resources/build-provenance.json'}
op,tp=preservation_contract(orig,md);assert op==tp and len(op['migrations'])==13 and len(op['tables'])==28
out=r/'field-public';out.mkdir();name='PUBLIC-'+label+'-DIRECT-JX-UPDATE-QA-NOT-INSTALL.zip';cn='PUBLIC-'+label+'-FIELD-CLEAN-QA-NOT-INSTALL.zip';(out/name).write_bytes(update);(out/cn).write_bytes(clean)
for file,kind,raw in [(name,'public-update',update),(cn,'public-clean',clean)]:
 a=audit(out/file,expected_kind=kind,expected_sha=H(raw));assert a['static']=='PASS' and a['release_authorized'] is False,a
rec=dict(status=('EXACT_FIELD_36C_PAYLOAD_DIRECT_JX_ENVELOPE_QA_ONLY' if next_c else 'EXACT_FIELD_36B_PAYLOAD_DIRECT_JX_ENVELOPE_QA_ONLY' if next_b else 'EXACT_FIELD_36A_PAYLOAD_DIRECT_JX_ENVELOPE_QA_ONLY' if successor else 'EXACT_FIELD_KF_PAYLOAD_DIRECT_JX_ENVELOPE_QA_ONLY'),component='public',source_commit=os.environ['GITHUB_SHA'],origin=origin,origin_zip_sha256=H(jx),origin_profile=op,target_profile=tp,target_tree_sha256=T(md),target_version=version,target_file=name,target_sha256=H(update),clean_file=cn,clean_sha256=H(clean),original_ke_update_sha256=H(ur) if not successor and not next_b and not next_c else None,original_ke_clean_sha256=H(cr) if not successor and not next_b and not next_c else None,base_update_sha256=H(ur),base_clean_sha256=H(cr),display_version=label,internal_build_id='C72' if next_c else 'C70' if next_b else 'C69' if successor else 'C65',changed_paths=changed,product_changes={n:{'before':row['before'],'after':row['after']} for n,row in changes['files'].items()},protected_count=6,migration_count=13,production_authorized=False,delivery_authorized=False,native_acceptance='NOT_RUN')
(out/'source-receipt.json').write_bytes(J(rec));contract=dict(schema='sokna-candidate-contract-v1',producer=dict(run_id='same_run',artifact='SCM-OPS-FIELD-'+label+'-EXACT-CANDIDATE'),component='public',source_authority=dict(approved_checkpoint=('Exact 36B successor; cumulative C71/C72 verified source; direct exact JX origin; native acceptance pending' if next_c else 'Field exact 36A successor; C70 F02/F03/F10 delta; direct exact JX origin; native acceptance pending' if next_b else 'Field exact KF successor; management verified C68 delta; direct exact JX origin; native acceptance pending' if successor else 'Field exact KE successor; direct exact JX origin; native acceptance pending'),source_sha256=i['source']['canonical_tree_sha256']),packages=[dict(file=name,sha256=H(update),kind='public-update',component='public',version=version),dict(file=cn,sha256=H(clean),kind='public-clean',component='public',version=version)],supporting_files=[dict(file='source-receipt.json',sha256=H((out/'source-receipt.json').read_bytes()))],production_authorized=False)
(out/'candidate-contract.json').write_bytes(J(contract));print('PASS exact field QA composition, protected owners and migrations',H(update),H(clean))