"""A23-56: reproducible source-only integration of the exact accepted toast CSS delta.
No installation, no delivery authority, no reinterpretation of HOLD."""
import sys,pathlib,zipfile,io,json,hashlib,stat,difflib
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
J=lambda d:(json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode()
TREE=lambda d:H(''.join(n+'\0'+H(v)+'\n' for n,v in sorted(d.items())).encode())
PARENT='d516163f3092f8f2cca25befbf8a4e83f55eebc0def862a05311ada0bf92f5b5'
DELTA='b78277c1cdc79f40bf3d90b217f50fd06749da0994d99e20269d22925185c9dc'
PINS={'local/public/assets/product-ui.css':{'before':'bf62c759d955c677f420ae20c9cc7335585e440f298282da72cae4f6cedfc7fa','after':'f3f87a98be2c51744fdca08e5c0efa6ab174b19f8e4214a5faff7392c5324874'},'public/assets/product-ui.css':{'before':'a1e79cd9edc3b36a987b8d730570896250a2ac72f50863664f93a579e0348c50','after':'43d426fa003f83c39cf9dd653cd0379960e7935d77fa199f74b54fda4cf0dd2e'}}
def read(b):
 with zipfile.ZipFile(io.BytesIO(b)) as z:
  ns=z.namelist()
  assert len(ns)==len(set(ns)) and z.testzip() is None
  assert all(n and not P(n).is_absolute() and '..' not in P(n).parts and '\\' not in n and ':' not in n and not n.endswith('/') for n in ns)
  assert all(not stat.S_ISLNK(i.external_attr>>16) for i in z.infolist())
  return {n:z.read(n) for n in ns}
def pack(d):
 b=io.BytesIO()
 with zipfile.ZipFile(b,'w') as z:
  for n,v in sorted(d.items()):
   i=zipfile.ZipInfo(n,(2026,12,1,0,0,0));i.create_system=3;i.external_attr=0o100644<<16;i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,v,compresslevel=9)
 raw=b.getvalue();assert read(raw)==d;return raw
def main():
 parent,delta,local,public,out=map(P,sys.argv[1:])
 assert H(parent.read_bytes())==PARENT and H(delta.read_bytes())==DELTA
 old=read(parent.read_bytes());m=json.loads(old['candidate-manifest.json'])
 assert m['stage']=='A23-55' and not m['production_authorized'] and not m['delivery_authorized']
 new={n:v for n,v in old.items() if n.startswith('source/')}
 assert len(new)==886
 evidence={}
 for comp,folder,artifact in [('local',local,15432664975),('public',public,15435176211)]:
  q=json.loads((folder/'receipt.json').read_text())
  assert q['component']==comp and q['source_sha256']==PARENT and q['status']=='PASS_TARGETED_PENDING_AND_CSS_CANDIDATE'
  assert not q['production_authorized'] and not q['field_host_tested'] and not q['all_required_ui_issues_covered']
  paths=[n for n in PINS if n.startswith(comp+'/')];assert len(paths)==1
  n=paths[0];pin=PINS[n];d=q['candidate_delta']
  assert d['path']==n.split('/',1)[1] and d['before']==pin['before'] and d['after']==pin['after'] and d['delta_sha256']==DELTA
  assert len(q['cases'])==7
  expected={('N05-pending-order-no-duplicate-toast',w) for w in [320,390,430]}|{('N06-candidate-toast-action-hit-test',w) for w in [320,390,430,1280]}
  assert {(r['case'],r['width']) for r in q['cases']}==expected
  for r in q['cases']:
   assert r['status']=='PASS'
   k=r['checks'];s=r['screenshot'];assert P(s['file']).name==s['file'] and H((folder/s['file']).read_bytes())==s['sha256']
   if r['case'].startswith('N05'):assert k['mocked_create_count']==1 and k['pending_modal_visible'] and k['no_duplicate_toast'] and not k['page_errors']
   else:assert k['all_action_centers_reachable'] and k['real_actionability_trial'] and len(k['actions'])==2 and all(x['reachable'] for x in k['actions'])
  key='source/'+n;assert H(new[key])==pin['before'];new[key]+=delta.read_bytes();assert H(new[key])==pin['after']
  evidence[comp]={'artifact_id':artifact,'receipt_sha256':H((folder/'receipt.json').read_bytes()),'cases':7}
 assert {n.removeprefix('source/') for n,v in new.items() if v!=old[n]}==set(PINS)
 assert set(new)=={n for n in old if n.startswith('source/')}
 changes=m['changed_or_added_relative_to_a21'].copy();assert len(changes)==37 and not set(changes)&set(PINS)
 changes.update(PINS)
 assert all(H(new['source/'+n])==p['after'] for n,p in changes.items())
 for c,count,migrations in [('local',627,93),('public',259,13)]:
  prefix='source/'+c+'/'
  files={n[len(prefix):]:v for n,v in new.items() if n.startswith(prefix)}
  assert len(files)==count
  sql={n:v for n,v in files.items() if n.startswith('database/migrations/') and n.endswith('.sql')}
  assert len(sql)==migrations and all(v==old[prefix+n] for n,v in sql.items())
 patch=''.join(''.join(difflib.unified_diff(old['source/'+n].decode().splitlines(True),new['source/'+n].decode().splitlines(True),fromfile='a/'+n,tofile='b/'+n)) for n in sorted(PINS)).encode()
 manifest=dict(m,stage='A23-56',scope='A23-55 plus exact two CSS files to prevent dialog toast action obstruction; no functional JS/PHP/SQL/service changes',parent_archive_sha256=PARENT,parent_delta=PINS,changed_or_added_relative_to_a21=changes,incremental_patch_sha256=H(patch),parent_metadata_sha256=H(old['candidate-manifest.json']),parent_product_files_unchanged=884,qa_evidence={'targeted_run':46536203683,'evidence':evidence,'isolated_browser_cases':14,'actual_field_tested':False},integrated_new_package_qa=False,factory_accepted=False,production_authorized=False,delivery_authorized=False)
 payload=new|{'candidate-manifest.json':J(manifest),'README-DO-NOT-INSTALL-FA.txt':'سورس A23-56 فقط برای QA؛ اصلاح دو فایل CSS اعلان پنجره. نصب و تحویل مجاز نیست.\n'.encode()}
 raw=pack(payload);assert pack(dict(reversed(list(payload.items()))))==raw
 out.mkdir(parents=True,exist_ok=False)
 (out/'SOKNA-A23-56-CUMULATIVE-SOURCE-QA-ONLY.zip').write_bytes(raw)
 (out/'A23-56-DIALOG-TOAST-QA.patch').write_bytes(patch)
 receipt={'status':'PASS_EXACT_SOURCE_INTEGRATION_QA_ONLY','source_sha256':H(raw),'parent_sha256':PARENT,'source_files':886,'unchanged':884,'changed_paths':PINS,'cumulative_paths':39,'local_tree':TREE({n[13:]:v for n,v in new.items() if n.startswith('source/local/')}),'public_tree':TREE({n[14:]:v for n,v in new.items() if n.startswith('source/public/')}),'browser_evidence':evidence,'patch_sha256':H(patch),'source_approved':False,'factory_accepted':False,'operator_package_created':False,'production_authorized':False,'delivery_authorized':False,'windows_policy':'KEEP'}
 (out/'source-integration-receipt.json').write_bytes(J(receipt));print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
