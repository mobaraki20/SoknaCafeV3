"""Reproduce the two-file A23-53 QA delta; no package or install authorization."""
import zipfile,io,json,hashlib,difflib,pathlib,sys,os
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest();J=lambda d:(json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode()
assert os.environ.get('GITHUB_ACTIONS')=='true'
parent=P(sys.argv[1]).read_bytes();root=P(sys.argv[2]);out=P(sys.argv[3]);out.mkdir(parents=True,exist_ok=True)
assert H(parent)=='dc256b982d969970b05eda5706f6a14c915332129afc01c49d71699b827f779f'
with zipfile.ZipFile(io.BytesIO(parent)) as z:
 assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
 assert all(not P(n).is_absolute() and '..' not in P(n).parts for n in z.namelist())
 old={n:z.read(n) for n in z.namelist()}
new={k:v for k,v in old.items() if k.startswith('source/')};diff=[]
record=json.loads(P(__file__).with_name('a23-53-public-order-outcome-delta.json').read_text())
changes=record['pins']
for p in sorted(changes):
 n='source/'+p;a=old[n];assert H(a)==changes[p]['before'];s=a.decode()
 for i,l,v in reversed(record['edits'][p]):s=s[:i]+v+s[i+l:]
 b=s.encode();assert H(b)==changes[p]['after'];new[n]=b
 diff.extend(difflib.unified_diff(a.decode().splitlines(True),s.splitlines(True),fromfile='a/'+p,tofile='b/'+p))
assert len(new)==886 and sum(k.startswith('source/local/') for k in new)==627 and all(new[k]==old[k] for k in new if k.startswith('source/local/'))
patch=''.join(diff).encode();assert H(patch)=='4515db9a858b5500497b82b887812a2c034bbfc746f36a5af6bf93b15d8301c7'
(out/'A23-53-PUBLIC-ORDER-OUTCOME-QA.patch').write_bytes(patch)
om=json.loads(old['candidate-manifest.json']);c=om['changed_or_added_relative_to_a21'].copy();assert not set(c)&set(changes);c.update(changes);assert len(c)==36
for p,d in c.items():assert H(new['source/'+p])==d['after'],p
manifest={'stage':'A23-53','status':'QA_SOURCE_ONLY_NOT_INSTALLABLE','scope':'A23-52 cumulative plus two Public-only client recovery and matching cart changes; Local unchanged; full real backend and operator review acceptance pending','parent_archive_sha256':H(parent),'base_archive_sha256':om['base_archive_sha256'],'base_count':884,'candidate_count':886,'parent_delta':changes,'changed_or_added_relative_to_a21':c,'incremental_patch_sha256':H(patch),'parent_metadata_sha256':H(old['candidate-manifest.json']),'parent_product_files_unchanged':884,'local_files':627,'public_files':259,'local_migrations':93,'public_migrations':13,'qa_evidence':{'targeted_transport_vm_cases':20,'browser_backend_integration_pending':True,'field_cause_unverified':True},'integrated_new_package_qa':False,'factory_accepted':False,'production_authorized':False,'delivery_authorized':False}
new.update({'candidate-manifest.json':J(manifest),'README-DO-NOT-INSTALL-FA.txt':'سورس A23-53 فقط برای QA؛ اصلاح بازیابی نتیجه ثبت سفارش در Public. نصب و تحویل مجاز نیست. پذیرش یکپارچه و میدانی باقی است.\n'.encode()})
def pack(d):
 b=io.BytesIO()
 with zipfile.ZipFile(b,'w') as z:
  for n,v in sorted(d.items()):
   i=zipfile.ZipInfo(n,(2026,11,30,0,0,0));i.create_system=3;i.external_attr=0o100644<<16;i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,v,compresslevel=9)
 return b.getvalue()
raw=pack(new);assert raw==pack(dict(reversed(list(new.items()))));assert H(raw)=='53dc34bc2940f2a1a3d28e23c3f79f6ee0709cbe8ed22e44c7aa2b1c04ce9a08',H(raw)
dest=out/'SOKNA-A23-53-CUMULATIVE-SOURCE-QA-ONLY.zip';dest.write_bytes(raw)
with zipfile.ZipFile(dest) as z:assert z.testzip() is None and {n:z.read(n) for n in z.namelist()}==new;z.extractall(root)
receipt={'checkpoint':'A23-53','source_sha256':H(raw),'bytes':len(raw),'patch_sha256':H(patch),'changed':changes,'local_unchanged':True,'paths_verified':36,'production_authorized':False};print(json.dumps(receipt,indent=2));(out/'a23-53-source-receipt.json').write_bytes(J(receipt))
