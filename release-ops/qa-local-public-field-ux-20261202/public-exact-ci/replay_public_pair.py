#!/usr/bin/env python3
"""Replay the frozen Public QA pair from reviewed overlays and public-only inputs.
No host mutation, no Local package/staff data, no production authorization.
"""
import argparse, hashlib, json, pathlib, subprocess, sys, tempfile
P=pathlib.Path
BASE=P(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'public-35jv-private-pair'))
import build_public_qa_pair as builder
sys.path.insert(0,str(BASE/'native-qa-plan'))
from qa_candidate import parameters, verify_workspace, zipmap
H=builder.H

def run():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('parent_clean',type=P,nargs='?');p.add_argument('bridge',type=P,nargs='?');p.add_argument('out',type=P,nargs='?');p.add_argument('--github-output',type=P);a=p.parse_args()
 plan=json.loads((BASE/'native-qa-plan/current-native-qa-plan.json').read_bytes())
 raw=(BASE/'native-qa-plan/current-public-receipt.json').read_bytes()
 params=parameters(plan,raw,'public');r=json.loads(raw)
 assert r['production_authorized'] is False
 if a.github_output:
  import re
  data=json.loads((BASE/'native-qa-plan/current-public-replay.json').read_bytes())
  assert set(data)=={'parent','bridge'}
  values={}
  for key,expected in [('parent',r['preintegration_clean_sha256']),('bridge',r['foundation_archive_sha256'])]:
   x=data[key];assert set(x)=={'artifact','run_id','file','sha256'} and x['sha256']==expected
   assert type(x['run_id']) is int and 0<x['run_id']<10**19
   assert isinstance(x['artifact'],str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,199}',x['artifact'])
   assert isinstance(x['file'],str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,199}\.zip',x['file'])
   for k in ('artifact','run_id','file'):values[key+'_'+k]=x[k]
  with a.github_output.open('a',encoding='utf-8',newline='\n') as f:
   for k,v in values.items():f.write(f'{k}={v}\n')
   for k in ('version','clean_file','update_file','clean_sha256','update_sha256','migration_count'):f.write(f'{k}={params[k]}\n')
  print('PASS validated Public replay parameters; no package or production authorization')
  return
 assert all((a.parent_clean,a.bridge,a.out)), 'REPLAY_INPUTS_REQUIRED'
 assert H(a.parent_clean.read_bytes())==r['preintegration_clean_sha256']==builder.PRE
 assert H(a.bridge.read_bytes())==r['foundation_archive_sha256']==builder.BRIDGE
 pins=BASE/'continuity-audit/public-source-pins.json'
 assert H(pins.read_bytes())==params['source_catalog_sha256']
 source=zipmap(a.parent_clean.read_bytes())
 assert 'tools/clean-install-identity-v1.json' in source
 del source['tools/clean-install-identity-v1.json']
 assert not any(n in source for n in ('config.php','install.lock','resources/update-trust-v1.json'))
 with tempfile.TemporaryDirectory(prefix='public-exact-qa-') as td:
  t=P(td);root=t/'source';root.mkdir()
  for n,b in source.items():
   f=root/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b)
  overlays=BASE/'db-backup-qa'
  for script in ('admission/apply_admission.py','backup-integration/apply_backup_integration.py','backup-integration/release-visibility/apply_release_visibility.py'):
   proof=json.loads(subprocess.check_output([sys.executable,str(overlays/script),str(root)],stderr=subprocess.PIPE))
   assert proof['production_authorized'] is False
  delta=(overlays/'backup-integration/local-resume/resume-delta.json').read_bytes()
  assert H(delta)=='175a61193a38bfab993664b481ce09591e2eaab4f6440ef791d41ec7b1863065'
  d=json.loads(delta);assert d['scope']=='LOCAL_POSTCOMMIT_CONTINUATION_QA_ONLY'
  allowed={'src/Update/RoutinePublicUpdateService.php','src/Http/EmergencyLocalHttpAdapter.php'}
  public={k.removeprefix('public/'):v for k,v in d['files'].items() if k.startswith('public/')}
  assert set(public)==allowed
  for n,v in public.items():
   f=root/n;assert H(f.read_bytes())==v['before']
   subprocess.run(['patch','--batch','--forward','--fuzz=0',str(f)],input=v['patch'].encode(),check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
   assert H(f.read_bytes())==v['after']
  actual={f.relative_to(root).as_posix():H(f.read_bytes()) for f in root.rglob('*') if f.is_file()}
  assert actual==json.loads(pins.read_bytes())['files'], 'PUBLIC_SOURCE_REPLAY_DRIFT'
  preview=(BASE/'customer-invoice-reprint/SHARED_STAFF_UI_MANIFEST.preview.json').read_bytes()
  assert H(preview)=='87351c9cd5322fd69558ddee3290e2b096eac5b0d564dbd2104d3074d5fb0c2f'
  shared=json.loads(preview);shared['local_version']=plan['local']['candidate']['version']
  sb=(json.dumps(shared,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
  assert H(sb)==r['shared_manifest_sha256']==builder.SHARED
  sharedfile=t/'shared-manifest.json';sharedfile.write_bytes(sb)
  subprocess.run([sys.executable,str(BASE/'public-35jv-private-pair/build_public_qa_pair.py'),str(root),str(pins),str(a.parent_clean),str(a.bridge),str(sharedfile),str(a.out),'--shared-manifest'],check=True,stdout=subprocess.PIPE)
  assert (a.out/'receipt.json').read_bytes()==raw
  proof=verify_workspace(plan,raw,'public',pins.read_bytes(),a.out)
  assert proof['production_authorized'] is False
  print(json.dumps({**proof,'replay_exact_bytes':True,'public_only_inputs':True},indent=2,sort_keys=True))
if __name__=='__main__':run()
