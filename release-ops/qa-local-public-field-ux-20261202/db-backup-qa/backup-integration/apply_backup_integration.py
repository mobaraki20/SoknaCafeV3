#!/usr/bin/env python3
"""Materialize the pinned backup integration overlay on the reviewed admission source.
This is source qualification, not an installer or a live deployment."""
import hashlib,json,pathlib,subprocess,sys
P=pathlib.Path
root=P(sys.argv[1]).resolve();here=P(__file__).resolve().parent
H=lambda b:hashlib.sha256(b).hexdigest()
blob=lambda b:hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
inventory=lambda: {p.relative_to(root).as_posix():H(p.read_bytes()) for p in root.rglob('*') if p.is_file()}
before=inventory()
d=json.loads((here/'backup-integration-delta.json').read_text())
assert d['scope']=='BACKUP_INTEGRATION_SOURCE_CANDIDATE_ONLY' and d['production_authorized'] is False
allowed={'emergency-next.php','resources/public-db-backup-profile-v1.json','src/Backup/ActivationBackupReceipt.php','src/Backup/PublicUpdateDbBackupProvider.php','src/Core/Bootstrap.php','src/Http/EmergencyLocalHttpAdapter.php','src/Update/IndependentEmergencyRoutineBridge.php','src/Update/RoutinePublicUpdateService.php'}
assert set(d['files'])==set(d['patches'])==allowed
native={'PublicDatabaseRecovery.php':'93862ab7374a7805cc6cf327499fd00ed8fd12e3','PublicBackupEnvelope.php':'1aab49278534a65725ad91d6f090a00d009ce888','PublicDatabaseWriteGate.php':'35a99fa01bd3e45306a50e266ddaa3fe5ce89c09'}
for name,hashes in d['files'].items():
    assert before.get(name)==hashes['before'],name
for name,pin in native.items():
    p=here.parent/name
    assert blob(p.read_bytes())==pin,name
    assert 'src/Backup/'+name not in before
for name,hashes in d['files'].items():
    path=root/name
    path.parent.mkdir(parents=True,exist_ok=True)
    data=d['patches'][name].encode()
    if hashes['before'] is None:path.write_bytes(data)
    else:
        subprocess.run(['patch','--batch','--forward','--fuzz=0',str(path)],input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True)
    assert H(path.read_bytes())==hashes['after'],name
for name,pin in native.items():
    path=root/'src/Backup'/name;path.write_bytes((here.parent/name).read_bytes())
    assert blob(path.read_bytes())==pin
after=inventory()
assert set(before)<=set(after)
assert {n for n in after if before.get(n)!=after[n]}==allowed|{'src/Backup/'+n for n in native}
assert all(after[n]==v for n,v in before.items() if n.startswith(('src/Emergency/','src/Recovery/','database/migrations/')) or n in ('recovery.php','emergency.php','resources/update-trust-v1.json'))
for n in sorted(set(after)-set(before)|allowed):
    if n.endswith('.php'):subprocess.run(['php','-l',str(root/n)],check=True,stdout=subprocess.PIPE)
print(json.dumps({'scope':'BACKUP_INTEGRATED_SOURCE_QA_ONLY','production_authorized':False,'files':{n:{'before':before.get(n),'after':after[n]} for n in sorted(after) if before.get(n)!=after[n]},'protected_unchanged':True,'migration_count':sum(n.startswith('database/migrations/') and n.endswith('.sql') for n in after)},indent=2))
