"""Build only affected Public C07 QA pair from pinned JZ and verified JY compatibility.
Reuse the existing package writer; no Local rebuild or delivery authorization."""
import os,pathlib,sys,json,subprocess
P=pathlib.Path;here=P(__file__).parent;r=P(os.environ['RUNNER_TEMP'])
assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('SCM_OPS_C07_INTEGRATED')=='YES'
sys.path.insert(0,str(here.parent/'public-35jv-private-pair'))
import build_public_qa_pair as b
from importlib.machinery import SourceFileLoader
H,J,tree=b.H,b.J,b.TREE
def pinned(path,digest):
 raw=path.read_bytes();assert H(raw)==digest;return raw
jz=pinned(r/'jy/PUBLIC-35JZ-C07-CONTROLLED-CLEAN-PENDING-RECEIPT.zip','6e6d0b90d5d5d48b9a8d62987ed089f640abf4a8f608d267088404425890e8f9')
ju=pinned(r/'jy/PUBLIC-35JZ-C07-CONTROLLED-UPDATE-PENDING-RECEIPT.zip','6733cf5a79b6984647fcad9a391c83bed67d019db6ab3e8a51bc31b8d4b79cb8')
old=b.readzip(jz);up=b.readzip(ju);pm=json.loads(up['manifest.json'])
assert b.managed(old)=={n[8:]:v for n,v in up.items() if n.startswith('payload/')}
assert tree(b.managed(old))==pm['target_managed_tree_sha256']
l={f.relative_to(r/'ops/local').as_posix():f.read_bytes() for f in (r/'ops/local').rglob('*') if f.is_file()}
assert tree(l)=='3c6d41a280d8a6cd6a040f4adf49bdfbe047d04ad7ccaaca883346b221981176'
subprocess.run([sys.executable,str(here/'ops05-lan-repair-patch-c07.py'),str(r/'ops/public')],check=True)
p={f.relative_to(r/'ops/public').as_posix():f.read_bytes() for f in (r/'ops/public').rglob('*') if f.is_file()}
assert set(p)==set(old)
changed={n for n in p if p[n]!=old[n]}
assert changed=={'assets/staff-app/public-hall-transport.js','assets/staff-app/hall-workspace.js'},changed
pv='3.0.0-g3.6-workspace.35ka-scm-ops-c07-lan-qa-20261212';pr='sokna-public-35ka-scm-ops-c07-lan-qa-20261212'
p['VERSION.txt']=(pv+'\n').encode()
shared=json.loads(p['resources/SHARED_STAFF_UI_MANIFEST.json'])
assert shared==json.loads(l['resources/SHARED_STAFF_UI_MANIFEST.json'])
for row in shared['files']:
 a=l[row['local_path']];z=p[row['public_path']]
 assert a==z and H(a)==row['sha256'] and len(a)==row['size'],row
for row in shared['host_exceptions']:
 a=l[row['local_path']];z=p[row['public_path']]
 assert H(a)==row['local_sha256'] and len(a)==row['local_size_bytes'],row
 if H(z)!=row['public_sha256']:
  assert row['public_path'] in changed
  row.update(public_sha256=H(z),public_size_bytes=len(z))
  row['reason']+=' C07 transport-aware natural account opening; unchanged exact Local counterpart.'
shared['classification_note']+=' Public host-exception ledger refreshed only; shared byte identity and Local version unchanged.'
p['resources/SHARED_STAFF_UI_MANIFEST.json']=J(shared)
o=json.loads(p['src/Update/emergency-owner-v1.json']);assert o['sha256']==H(p['src/Update/EmergencyOwnerCandidate.php']);o['release_version']=pv;p['src/Update/emergency-owner-v1.json']=J(o)
k='resources/release-identity-v1.json';i=json.loads(p[k]);ex=set(i['source']['digest_excludes']);i.update(version=pv,release_set_id=pr,qualification={'tier':'CONTROLLED_OPERATOR_FIELD_ACCEPTANCE_PENDING','claim_rule':'QA only; exact native and controlled delivery receipt required; no live authorization.'})
i['source'].update(source_ref=os.environ['GITHUB_SHA'],managed_file_count=len(b.managed(p)),canonical_file_count=len(set(b.managed(p))-ex),canonical_tree_sha256=b.CANON(b.managed(p),ex));p[k]=J(i)
k='resources/build-provenance.json';v=json.loads(p[k]);v.update(version=pv,release_set_id=pr,source_commit=os.environ['GITHUB_SHA'],classification='CONTROLLED_OPERATOR_FIELD_ACCEPTANCE_PENDING',scope='C07 LAN source repair only; QA exact candidate',operator_warning='NOT INSTALL; separate exact native, source review and delivery receipts required.',installation_authorized=False,production_authorized=False,full_business_acceptance=False,installed_host_accepted=False,production_host_install_verified=False,target_host_install_verified=False,consolidated_source_sha256=b.CANON(b.managed(p),ex));p[k]=J(v)
m=b.managed(p);protected={n:v for n,v in p.items() if b.stable(n)}
for n in old:
 if b.stable(n) or b.recovery(n) or n.startswith('database/migrations/'):assert old[n]==p[n],n
cid=json.loads(p.pop('tools/clean-install-identity-v1.json'));cid.update(version=pv,managed_tree_sha256=tree(m),files=b.rows(m),protected_files=b.rows(protected));p['tools/clean-install-identity-v1.json']=J(cid)
pm.update(version=pv,target_managed_tree_sha256=tree(m),files=b.rows(m))
pm['provenance'].update(build='C07 LAN exact source repair; existing factory writer',qualification_qa_run='EXACT_FINAL_DELIVERY_RECEIPT_REQUIRED',installation_authorized=False,production_host_qualified=False)
cn='PUBLIC-35KA-C07-CONTROLLED-CLEAN-PENDING-RECEIPT.zip';un='PUBLIC-35KA-C07-CONTROLLED-UPDATE-PENDING-RECEIPT.zip'
stamp=(2026,12,12,0,0,0);cr=b.pack(p,stamp);ur=b.pack({'manifest.json':J(pm)}|{'payload/'+n:v for n,v in m.items()},stamp)
assert b.managed(b.readzip(cr))=={n[8:]:v for n,v in b.readzip(ur).items() if n.startswith('payload/')}
out=r/'candidate-public';out.mkdir()
rows=[]
for name,raw,kind in [(cn,cr,'public-clean'),(un,ur,'public-update')]:
 (out/name).write_bytes(raw);rows.append(dict(file=name,sha256=H(raw),kind=kind,component='public',version=pv))
rec=dict(status='EXACT_SOURCE_CANDIDATE_PENDING_NATIVE',component='public',version=pv,source_commit=os.environ['GITHUB_SHA'],source_delta=[{'path':n,'old_sha256':H(old[n]),'new_sha256':H(p[n])} for n in sorted(p) if p[n]!=old[n]],packages=rows,production_authorized=False,delivery_authorized=False,native_acceptance='NOT_RUN',target_tree=tree(m),canonical_tree=i['source']['canonical_tree_sha256'],migrations=13,origin=pm['compatibility']['supported_baselines'][0],origin_zip_sha256='220e0026d361e4116045e89407011b56343be76f9211629761deac3e0fd0b5be',clean_sha256=H(cr),update_sha256=H(ur),parent_clean_sha256=H(jz),parent_update_sha256=H(ju),unchanged_local_tree=tree(l))
(out/'source-receipt.json').write_bytes(J(rec))
contract={'schema':'sokna-candidate-contract-v1','producer':{'run_id':'same_run','artifact':'SCM-OPS-C07-PUBLIC-LAN-EXACT-CANDIDATE'},'component':'public','source_authority':{'approved_checkpoint':'C07 repair approved scope; candidate only, exact new native acceptance pending','source_sha256':rec['canonical_tree']},'packages':rows,'supporting_files':[{'file':'source-receipt.json','sha256':H(J(rec))}],'production_authorized':False}
(out/'candidate-contract.json').write_bytes(J(contract))
# Install exactly the bytes of the freshly produced Clean candidate in the lab.
for n,v in p.items():(r/'ops/public'/n).write_bytes(v)
assert {f.relative_to(r/'ops/public').as_posix():f.read_bytes() for f in (r/'ops/public').rglob('*') if f.is_file()}==b.readzip(cr)
print('PASS exact Public pair, regenerated identity and clean/update parity',H(cr),H(ur),flush=True)
