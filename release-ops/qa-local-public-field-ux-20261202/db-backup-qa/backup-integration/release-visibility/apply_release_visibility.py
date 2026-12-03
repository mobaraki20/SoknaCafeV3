#!/usr/bin/env python3
"""Apply exactly three readback/continuation corrections to the integrated QA source.
No product deployment; no modifications to Local, frozen owners, or migrations.
"""
import hashlib,json,pathlib,subprocess,sys
P=pathlib.Path
root=P(sys.argv[1]).resolve();here=P(__file__).resolve().parent
H=lambda b:hashlib.sha256(b).hexdigest()
d=json.loads((here/'release-visibility-delta.json').read_text())
assert d['scope']=='POSTCOMMIT_VISIBILITY_FIX_QA_ONLY' and d['production_authorized'] is False
allowed={'src/Update/RoutinePublicUpdateService.php','src/Update/IndependentEmergencyRoutineBridge.php','src/Health/PublicHealthService.php'}
assert set(d['files'])==allowed
inventory=lambda:{p.relative_to(root).as_posix():H(p.read_bytes()) for p in root.rglob('*') if p.is_file()}
before=inventory()
for n,v in d['files'].items():
 assert before.get(n)==v['before'],n
 assert (root/n).is_file() and not (root/n).is_symlink(),n
for n,v in d['files'].items():
 p=root/n
 subprocess.run(['patch','--batch','--forward','--fuzz=0',str(p)],input=v['patch'].encode(),check=True,stdout=subprocess.PIPE)
 assert H(p.read_bytes())==v['after'],n
 subprocess.run(['php','-l',str(p)],check=True,stdout=subprocess.PIPE)
after=inventory()
assert set(before)==set(after) and {n for n in after if after[n]!=before[n]}==allowed
print(json.dumps({'scope':d['scope'],'production_authorized':False,'files':{n:{'before':before[n],'after':after[n]} for n in sorted(allowed)},'other_files_unchanged':True},indent=2))
