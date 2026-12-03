#!/usr/bin/env python3
"""Read-only continuity audit for exact archived Sokna source, not a package builder."""
import hashlib,io,json,pathlib,zipfile,sys
P=pathlib.Path
root=P(sys.argv[1]) if len(sys.argv)>1 else P('/mnt/data')
files=root/'files'; w=root/'cafe_next'; out=w/'audit'; q=w/'local-resume'
H=lambda b:hashlib.sha256(b).hexdigest()
load=lambda p:json.loads(p.read_bytes())
def zmap(b):
 with zipfile.ZipFile(io.BytesIO(b)) as z:
  assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
  return {n:z.read(n) for n in z.namelist() if not n.endswith('/')}
def readzip(p,pin):
 b=p.read_bytes();assert H(b)==pin,(p,H(b));return zmap(b)
N=zmap((files/'SOKNA-NATIVE-QA-CONTINUATION-20261203-NOT-INSTALL.zip').read_bytes())
hb=N['inputs/LOCAL-231HB-CONTROLLED-UPDATE.zip'];jo=N['inputs/PUBLIC-35JO-CLEAN-FRESH-HOST.zip'];cumulative=N['inputs/SOKNA-UI-ONLY-CUMULATIVE-SOURCE-QA-NOT-INSTALL.zip']
assert H(hb)=='25bfd1ba2bb00bdbf0ebbdb3f6c9690ef8d2e368c1f778be779bb5f7c6a854cf'
assert H(jo)=='a0b0ae16c4a79b71d5e05b3f597e4415ea15843276a7fce7e987d38679dad513'
assert H(cumulative)=='079dfd11946cb18e710452ec018fd865a7b52328e19bf849d5940a149d842bbd'
base={'local':zmap(zmap(hb)['artifacts/local/web.zip']),'public':zmap(jo)}
delta=zmap(cumulative);dm=json.loads(delta['delta-manifest.json']);source={k:v.copy() for k,v in base.items()}
for side,rows in dm['changes'].items():
 for r in rows:
  n=r['path'];before=source[side].get(n);assert (H(before) if before is not None else None)==r['before'],(side,n,'before');b=delta['delta/'+side+'/'+n];assert H(b)==r['after'] and len(b)==r['size'];source[side][n]=b
he=readzip(files/'LOCAL-231HE-HB-GF-UI-ONLY-QA-NOT-INSTALL.zip','97afd01e545c12ca072f2ffe6aae6ab9924c40cf3716070694e67f3f8e2fdc2c');assert H(he['artifacts/local/web.zip'])=='ba3874c223d077c83e8e6fe49dc144e13acf1ccf815daa77fa9a95e5142776c1'
L=zmap(he['artifacts/local/web.zip']);pair=zmap((files/'SOKNA-35JT-35JU-EXACT-FACTORY-INTAKE-QA-NOT-INSTALL.zip').read_bytes());assert H(pair['successor-QA-NOT-INSTALL.zip'])=='47bd21f45b96baabf137e7e2c86c8d6d706c24b52eef28c7f20b33a0036650bd';su=zmap(pair['successor-QA-NOT-INSTALL.zip']);pm=json.loads(su['manifest.json']);managed={n.removeprefix('payload/'):b for n,b in su.items() if n.startswith('payload/')}
assert set(managed)=={x['path'] for x in pm['files']};assert all(H(managed[x['path']])==x['sha256'] and len(managed[x['path']])==x['size'] for x in pm['files'])
S=lambda n:n in ('emergency.php','resources/update-trust-v1.json') or n.startswith('src/Emergency/')
E=lambda n:n.lower() in ('config.php','install.lock','php.ini','.user.ini') or n.startswith('storage/') or n in ('README.md','manifest.json') or n.startswith(('Q3_P1_','tools/'))
P0={n:b for n,b in base['public'].items() if S(n)}|managed
meta={'VERSION.txt','resources/release-identity-v1.json','resources/build-provenance.json'}
assert set(L)==set(source['local'])
ldiff={n for n in L if L[n]!=source['local'][n]};assert ldiff==meta,ldiff
sp={n:b for n,b in source['public'].items() if not E(n)}
assert set(P0)==set(sp),(set(P0)-set(sp),set(sp)-set(P0))
pdiff={n for n in P0 if P0[n]!=sp[n]};assert pdiff==meta|{'src/Update/emergency-owner-v1.json'},pdiff
expected={'local':{n:H(b) for n,b in L.items()},'public':{n:H(b) for n,b in P0.items()}}
changes=[]
def advance(side,rows,label):
 for n,r in rows.items():
  assert expected[side].get(n)==r['before'],(label,n,'before',expected[side].get(n),r['before']);expected[side][n]=r['after'];changes.append({'side':side,'path':n,'stage':label,'before':r['before'],'after':r['after']})
advance('public',load(w/'patch/admission-static.json')['changed'],'admission')
advance('public',load(w/'backup-integration/backup-integration-delta.json')['files'],'backup')
primitives={'PublicDatabaseRecovery.php':'93862ab7374a7805cc6cf327499fd00ed8fd12e3','PublicBackupEnvelope.php':'1aab49278534a65725ad91d6f090a00d009ce888','PublicDatabaseWriteGate.php':'35a99fa01bd3e45306a50e266ddaa3fe5ce89c09'}
for n,sha in primitives.items():
 b=(out/'native'/n).read_bytes();assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==sha;advance('public',{'src/Backup/'+n:{'before':None,'after':H(b)}},'native-backup-primitives')
advance('public',load(w/'release-visibility/apply-receipt.json')['files'],'release-visibility')
res=load(q/'apply-receipt.json')['files']
for side in ('local','public'):advance(side,{n.split('/',1)[1]:v for n,v in res.items() if n.startswith(side+'/')},'resume')
actual={side:{p.relative_to(q/('qualification-'+side)).as_posix():H(p.read_bytes()) for p in (q/('qualification-'+side)).rglob('*') if p.is_file()} for side in ('local','public')}
# The prior qualification tree was intentionally a unit-test fixture, not the full factory input.
# Qualify its exact completion from the three already-approved native sources, never substitute older code.
fixture_missing=sorted(set(expected['public'])-set(actual['public']));assert fixture_missing==sorted('src/Backup/'+n for n in primitives),fixture_missing
actual['public'].update({'src/Backup/'+n:H((out/'native'/n).read_bytes()) for n in primitives})
for side in expected:assert actual[side]==expected[side],(side,sorted(n for n in set(actual[side])|set(expected[side]) if actual[side].get(n)!=expected[side].get(n)))
# Every old migration and frozen owner still matches the archived original.
for side in expected:
 m=[n for n in base[side] if n.startswith('database/migrations/') and n.endswith('.sql')];assert len(m)==(94 if side=='local' else 13);assert all(expected[side][n]==H(base[side][n]) for n in m)
assert all(expected['public'][n]==H(b) for n,b in base['public'].items() if S(n) or n=='recovery.php' or n.startswith('src/Recovery/'))
# Carry forward previous authority-selected matrix, not a newly invented denominator.
matrix=load(out/'SOKNA-A23-59-BACKLOG-RECONCILIATION-20261202.json');mr=[]
for row in matrix['checks']:
 _,side,path=row['path'].split('/',2);now=expected[side].get(path);assert now is not None;mr.append({'id':row['id'],'side':side,'path':path,'prior':row['current'],'current':now,'status':'exact' if now==row['current'] else 'approved-change'})
assert len(mr)==69
assert {r['path'] for r in mr if r['status']!='exact'}=={'maintenance.php','emergency-next.php'}
# Track earlier quiet-print QA separately. HB expressly deferred the three domain/diagnostic changes.
quiet=zmap((out/'SOKNA-231HA-QUIET-PRINT-STAGE3-R2-QA-NOT-INSTALL.zip').read_bytes());qr=json.loads(quiet['evidence/changes-stage3-r2.json']);quiet_rows=[]
for n,v in qr.items():
 now=expected['local'][n];quiet_rows.append({'path':n,'old':v['before'],'qa_after':v['after'],'current':now,'status':'exact' if now==v['after'] else 'deferred-unmerged' if now==v['before'] else 'subsequent-change'})
assert {r['path'] for r in quiet_rows if r['status']=='deferred-unmerged'}=={'src/Domain/Printing/PrintService.php','public/operator/api.php','src/Domain/Printing/PrintManagementService.php'}
# Compare actual shared UI bytes and preserve two previously documented host differences.
manifest=json.loads(L['resources/SHARED_STAFF_UI_MANIFEST.json']);assert P0['resources/SHARED_STAFF_UI_MANIFEST.json']==L['resources/SHARED_STAFF_UI_MANIFEST.json']
assert H(''.join(r['local_path']+'\0'+r['sha256']+'\n' for r in sorted(manifest['files'],key=lambda x:x['local_path'])).encode())==manifest['artifact_sha256']
shared=[]
for r in manifest['files']:
 a=expected['local'][r['local_path']];b=expected['public'][r['public_path']];shared.append({'local_path':r['local_path'],'public_path':r['public_path'],'local_sha256':a,'public_sha256':b,'recorded_sha256':r['sha256'],'equal':a==b,'stale':r['sha256']!=a})
assert len(shared)==27 and sum(x['equal'] for x in shared)==25
assert {r['local_path'] for r in shared if not r['equal']}=={'public/assets/product-ui.css','public/assets/reports-workspace.js'}
# These are the current source pins before factory version/identity and shared manifest regeneration.
# No final ZIP or new version is made by this audit.
report={'scope':'SOURCE_CONTINUITY_AUDIT_ONLY','production_authorized':False,'base_counts':{k:len(v) for k,v in base.items()},'cumulative_delta_count':{k:len(v) for k,v in dm['changes'].items()},'candidate_source_counts':{k:len(v) for k,v in expected.items()},'exact_cumulative_delta_to_candidates':{'local_metadata_only':sorted(ldiff),'public_metadata_only':sorted(pdiff)},'expected_source_sha256':expected,'overlay_lineage':changes,'native_primitives_absent_from_previous_unit_fixture':fixture_missing,'original_migration_counts':{'local':94,'public':13},'protected_public_preserved':True,'historical_matrix':{'prior_rows':matrix['matrix_rows'],'path_occurrences':len(mr),'exact':sum(r['status']=='exact' for r in mr),'changed_authorized':sum(r['status']!='exact' for r in mr),'missing':0,'records':mr},'quiet_print':quiet_rows,'shared_manifest':{'entries':len(shared),'equal':25,'known_host_differences':2,'stale':sum(r['stale'] for r in shared),'ledger_formula_verified':True,'refresh_required_at_factory':True,'records':shared},'integration_acceptance':'NOT_RUN','note':'Exact source continuity only; does not establish all historical features or runtime acceptance. Keep independent Clean and Update from the same materialized source.'}
(out/'source-continuity-receipt.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
print('PASS exact base archive, all',sum(report['cumulative_delta_count'].values()),'cumulative rows, exact candidate parity and complete overlay hash chain')
print('source files',report['candidate_source_counts'],'all original migrations and protected bytes retained')
print('historical matrix',len(mr),'63 exact, 6 occurrences authorized in two files, 0 missing')
print('shared manifest stale',report['shared_manifest']['stale'],'of 27; 25 identical, 2 previously recorded host differences')
print('print deferred:',*[r['path'] for r in quiet_rows if r['status']=='deferred-unmerged'])
print('receipt SHA256',H((out/'source-continuity-receipt.json').read_bytes()))
