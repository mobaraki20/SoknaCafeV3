#!/usr/bin/env python3
"""Apply four exact source patches to disposable, prequalified QA source trees only."""
import hashlib,json,pathlib,subprocess,sys
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
assert len(sys.argv)==3,'usage: apply_resume.py <231he-exact-web-root> <public-postcommit-visibility-source-root>'
roots={n:P(p).resolve(strict=True) for n,p in zip(('local','public'),sys.argv[1:])}
assert roots['local']!=roots['public'] and all(p.is_dir() for p in roots.values())
assert all(not (p/'config.php').exists() and not (p/'install.lock').exists() for p in roots.values()),'source only, not installed host'
d=json.loads((P(__file__).parent/'resume-delta.json').read_text())
assert d['scope']=='LOCAL_POSTCOMMIT_CONTINUATION_QA_ONLY'
assert d['local_outer_sha256']=='97afd01e545c12ca072f2ffe6aae6ab9924c40cf3716070694e67f3f8e2fdc2c'
assert d['local_inner_sha256']=='ba3874c223d077c83e8e6fe49dc144e13acf1ccf815daa77fa9a95e5142776c1'
allowed={'local/src/Domain/PublicEdge/PublicEdgePublisherService.php','local/public/assets/system-diagnostics.js','public/src/Update/RoutinePublicUpdateService.php','public/src/Http/EmergencyLocalHttpAdapter.php'}
assert set(d['files'])==allowed
inventory=lambda:{k+'/'+p.relative_to(root).as_posix():H(p.read_bytes()) for k,root in roots.items() for p in root.rglob('*') if p.is_file()}
before=inventory()
assert sum(n.startswith('local/') for n in before)==629
assert sum(n.startswith('local/database/migrations/') and n.endswith('.sql') for n in before)==94
assert sum(n.startswith('public/database/migrations/') and n.endswith('.sql') for n in before)==13
for n,v in d['files'].items():
 k,rel=n.split('/',1);p=roots[k]/rel;assert p.is_file() and not p.is_symlink() and p.resolve()==p and before.get(n)==v['before'],n
for n,v in d['files'].items():
 k,rel=n.split('/',1);p=roots[k]/rel
 subprocess.run(['patch','--batch','--forward','--fuzz=0',str(p)],input=v['patch'].encode(),check=True,stdout=subprocess.PIPE)
 assert H(p.read_bytes())==v['after'],n
 subprocess.run(['php','-l',str(p)] if n.endswith('.php') else ['node','--check',str(p)],check=True,stdout=subprocess.PIPE)
after=inventory()
assert set(before)==set(after) and {n for n in after if before[n]!=after[n]}==allowed
print(json.dumps({'scope':d['scope'],'production_authorized':False,'files':{n:{'before':before[n],'after':after[n]} for n in sorted(allowed)},'local_file_count':629,'local_unchanged_files':627,'local_migrations':94,'public_file_count':sum(n.startswith('public/') for n in after),'public_migrations':13,'all_other_files_unchanged':True},indent=2))
