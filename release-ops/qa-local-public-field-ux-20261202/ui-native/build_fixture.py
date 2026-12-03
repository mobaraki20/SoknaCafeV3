#!/usr/bin/env python3
"""Exact QA fixtures, not a release, no deployment. Regenerate identity from the final source bytes."""
import argparse,hashlib,json,pathlib,zipfile,sys
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
J=lambda x:(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
def rd(root): return {p.relative_to(root).as_posix():p.read_bytes() for p in root.rglob('*') if p.is_file()}
def zread(path):
 with zipfile.ZipFile(path) as z:
  assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
  return {n:z.read(n) for n in z.namelist() if not n.endswith('/')}
def zipout(path,files):
 with zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED) as z:
  for n,b in sorted(files.items()):
   info=zipfile.ZipInfo(n,(2026,12,3,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.create_system=3;info.external_attr=0o100644<<16;z.writestr(info,b)
 assert zread(path)==files
RUNTIME={'config.php','install.lock','php.ini','.user.ini'}
def runtime(n): return n.lower() in RUNTIME or n.startswith('storage/')
def sourceonly(n): return n in ('README.md','manifest.json') or n.startswith(('Q3_P1_','tools/'))
def stable(n): return n in ('emergency.php','resources/update-trust-v1.json') or n.startswith('src/Emergency/')
def frozen(n): return stable(n) or n=='recovery.php' or n.startswith(('src/Recovery/','database/migrations/'))
def mp(d):return {n:b for n,b in d.items() if not runtime(n) and not sourceonly(n) and not stable(n)}
def tree(d):return H(''.join(n+'\0'+H(b)+'\n' for n,b in sorted(d.items())).encode())
def canon(d):return H(''.join(n+'\0'+str(len(b))+'\0'+H(b)+'\n' for n,b in sorted(d.items())).encode())
def rows(d):return [{'path':n,'sha256':H(b),'size':len(b)} for n,b in sorted(d.items())]
POLICY='sokna-public-runtime-excluded-v1'
V='3.0.0-g3.6-workspace.35jt-ui-only-qa'; W='3.0.0-g3.6-workspace.35ju-ui-only-qa'; L='3.0.0-g6.2-workspace.231hd-ui-only-qa'
ORIGIN='3.0.0-g3.6-workspace.35jo-disaster-recovery-qa-20261202'
BASE='3accb530e773450296e4c8bfbb668774bb9fe0974919015ef894cb54f054c253'
EXACT='a0b0ae16c4a79b71d5e05b3f597e4415ea15843276a7fce7e987d38679dad513'
SOURCE='079dfd11946cb18e710452ec018fd865a7b52328e19bf849d5940a149d842bbd'
METADATA={'resources/build-provenance.json','resources/release-identity-v1.json'}
def versioned(d,v,bases,public):
 d=d.copy();d['VERSION.txt']=(v+'\n').encode();rid='sokna-qa-only-'+v
 if public:
  owner=json.loads(d['src/Update/emergency-owner-v1.json']);owner.update(release_version=v,sha256=H(d['src/Update/EmergencyOwnerCandidate.php']));d['src/Update/emergency-owner-v1.json']=J(owner)
 p=json.loads(d['resources/build-provenance.json']);p.update(version=v,release_set_id=rid,classification='QUARANTINED_EXACT_CANDIDATE',consolidated_source_sha256=SOURCE,scope='QA only: UI-only bridge and successor exact-source fixture',operator_warning='NOT INSTALL; native HTTP and field acceptance NOT RUN',production_host_install_verified=False,installed_host_accepted=False,full_business_acceptance=False,operator_preflight_required=True)
 d['resources/build-provenance.json']=J(p);managed=mp(d) if public else d
 c={n:b for n,b in managed.items() if n not in METADATA};i=json.loads(d['resources/release-identity-v1.json']);i.update(version=v,release_set_id=rid,baseline={'mode':'exact_compatible_allowlist','source_versions':bases},qualification={'claim_rule':'QA fixture only, NOT INSTALL','tier':'QUARANTINED_EXACT_CANDIDATE'});i['source'].update(managed_file_count=len(managed),canonical_file_count=len(c),canonical_tree_sha256=canon(c),source_ref='Exact cumulative QA source SHA256:'+SOURCE);d['resources/release-identity-v1.json']=J(i)
 if public:
  d['tools/clean-install-identity-v1.json']=J(dict(format='sokna-public-clean-install-identity-v1',component='public-edge',managed_tree_policy=POLICY,version=v,managed_tree_sha256=tree(mp(d)),files=rows(mp(d)),protected_files=rows({n:b for n,b in d.items() if stable(n)})))
 return d
def manifest(before,after,bridge=False):
 m={'format':'sokna-component-package-v1','schema_version':1,'component':'public-edge','version':after['VERSION.txt'].decode().strip(),'contracts':{'local_public_contract':1,'public_managed_tree_policy':POLICY},'compatibility':{'supported_baselines':[{'version':before['VERSION.txt'].decode().strip(),'managed_tree_sha256':tree(mp(before))}]},'target_managed_tree_sha256':tree(mp(after)),'files':rows(mp(after)),'qualification':'QA_ONLY_NOT_INSTALL'}
 if bridge:m['contracts']['legacy_bridge_v1']=True
 return m
def main():
 p=argparse.ArgumentParser();p.add_argument('source',type=P);p.add_argument('old_public',type=P);p.add_argument('delta_archive',type=P);p.add_argument('out',type=P);a=p.parse_args();assert H(a.old_public.read_bytes())==EXACT and H(a.delta_archive.read_bytes())==SOURCE;old=zread(a.old_public);assert tree(mp(old))==BASE;assert len(old)==259
 local=rd(a.source/'local');pub=rd(a.source/'public');assert len(local)==629 and len(pub)==260
 assert set(local)==set(json.loads(local['resources/local-managed-files-v1.json'])['files']);assert not any(map(runtime,pub));assert {n:b for n,b in old.items() if frozen(n)}=={n:b for n,b in pub.items() if frozen(n)}
 print('PASS original owner, migration and complete source scope')
 a.out.mkdir();(a.out/'.qa-only').write_text('QA ONLY; NOT INSTALL\n')
 first=versioned(pub,V,[ORIGIN],True);second=versioned(first,W,[V],True);local=versioned(local,L,[local['VERSION.txt'].decode().strip()],False)
 for label,before,after,bridge in [('bridge',old,first,True),('successor',first,second,False)]:
  m=manifest(before,after,bridge);payload=mp(after);zipout(a.out/(label+'-QA-NOT-INSTALL.zip'),{'manifest.json':J(m),**{'payload/'+n:b for n,b in payload.items()}});(a.out/(label+'-manifest.json')).write_bytes(J(m))
  for n,b in before.items():
   if frozen(n):assert after[n]==b
  owner=json.loads(after['src/Update/emergency-owner-v1.json']);assert owner['release_version']==after['VERSION.txt'].decode().strip() and owner['sha256']==H(after['src/Update/EmergencyOwnerCandidate.php'])
  for root in [a.out/(label+'-clean')]:
   for n,b in after.items():f=root/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b)
   assert rd(root)==after
  print('PASS',label,'exact stable bytes and regenerated Emergency owner identity; target',m['target_managed_tree_sha256'])
 zipout(a.out/'local-web-QA-NOT-INSTALL.zip',local)
 r={'status':'QA_ONLY_NOT_INSTALL','native_http':'NOT_RUN','source_sha256':SOURCE,'base_tree':BASE,'local_version':L,'public_bridge_version':V,'public_successor_version':W,'local_web_sha256':H((a.out/'local-web-QA-NOT-INSTALL.zip').read_bytes()),'bridge_sha256':H((a.out/'bridge-QA-NOT-INSTALL.zip').read_bytes()),'successor_sha256':H((a.out/'successor-QA-NOT-INSTALL.zip').read_bytes()),'bridge_tree':tree(mp(first)),'successor_tree':tree(mp(second))}
 (a.out/'receipt.json').write_bytes(J(r));print(json.dumps(r,indent=2))
if __name__=='__main__':main()
