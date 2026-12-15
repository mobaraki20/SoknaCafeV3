"""C46: exact KC payload, new exact JX origin-specific envelope.
Existing outer manifest controls admission; never mutate source/target product bytes."""
import pathlib,json,hashlib,os,sys,shutil,zipfile
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest();r=P(os.environ['RUNNER_TEMP']).resolve()
assert os.getenv('GITHUB_ACTIONS')=='true' and os.getenv('RUNNER_ENVIRONMENT')=='github-hosted'
sys.path.insert(0,str(P('release-ops/qa-local-public-field-ux-20261202/public-exact-ci').resolve()))
sys.path.insert(0,str(P('release-ops').resolve()))
from prepare_transition_origin import preservation_contract,b
from audit import audit
jx=r/'jx/PUBLIC-35JX-CLEAN-QA-NOT-INSTALL.zip'
kc=r/'kc/PUBLIC-35KC-DEVICE-CLEAN-QA-NOT-INSTALL.zip'
ku=r/'kc/PUBLIC-35KC-DEVICE-UPDATE-QA-NOT-INSTALL.zip'
pins={jx:'080d62d0288afa345754bd891a0f356b437bf8839bd1c1949a2b7cebc5756cae',kc:'beb2a0de7377060d142b13e34836dbcb10e614f7e45a48ebf34426f0dc34941d',ku:'a4dec7a8251fa5a30f40d021bf1c3723fb5dfa522e045f07df7c005109b491bb'}
for p,h in pins.items():
 assert H(p.read_bytes())==h and zipfile.ZipFile(p).testzip() is None
old=b.readzip(jx.read_bytes());cl=b.readzip(kc.read_bytes());uu=b.readzip(ku.read_bytes());m=json.loads(uu['manifest.json']);d={n[8:]:v for n,v in uu.items() if n.startswith('payload/')}
origin={'version':old['VERSION.txt'].decode().strip(),'managed_tree_sha256':b.TREE(b.managed(old))}
assert origin=={'version':'3.0.0-g3.6-workspace.35jx-n06-correction-qa-20261207','managed_tree_sha256':'020ebe96301bb7a0367f082529fcdf220fe31723c2ba0c28f44f298484faa652'}
assert b.managed(cl)==d and b.TREE(d)==m['target_managed_tree_sha256']=='a9baf698c90f71f5db5cf9dce28f823d0914b53fc3e70798b9f0e26ed83a6291'
assert m['version']==cl['VERSION.txt'].decode().strip() and len(m['version'])<=64
assert m['compatibility']['supported_baselines']==[{'version':'3.0.0-g3.6-workspace.35kb-scm-ops-c24-purchase-qa-20261213','managed_tree_sha256':'ec2928f9dc285802adbce530f40996bac1698e9bb96e7ac262b223c8018a37c9'}]
assert {n:v for n,v in old.items() if b.stable(n)}=={n:v for n,v in cl.items() if b.stable(n)} and len([n for n in old if b.stable(n)])==6
assert {n:v for n,v in old.items() if b.recovery(n)}=={n:v for n,v in d.items() if b.recovery(n)}
op,tp=preservation_contract(old,d);assert op==tp and len(op['migrations'])==13 and len(op['tables'])==28
assert b.rows(d)==m['files'] and set(uu)=={'manifest.json'}|{'payload/'+n for n in d}
assert m['provenance']['installation_authorized'] is False
# The exact product identity remains unchanged, including its KB build ancestry.
# Only this separately scoped outer manifest declares JX as its exact admitted origin.
# Existing KB envelope remains intact and retains its previous evidence.
out=r/'c46-public';out.mkdir()
name='PUBLIC-35KC-DIRECT-JX-UPDATE-QA-NOT-INSTALL.zip'
m['compatibility']['supported_baselines']=[origin]
m['provenance']['build']='C46 origin-specific envelope of exact C43 KC payload; exact JX preservation verified'
new=b.pack({'manifest.json':b.J(m),**{'payload/'+n:v for n,v in d.items()}},(2026,12,15,0,0,0))
p=out/name;p.write_bytes(new);z=b.readzip(new)
assert set(z)==set(uu) and {n for n in z if z[n]!=uu[n]}=={'manifest.json'}
a=audit(p,expected_kind='public-update',expected_sha=H(new));assert a['static']=='PASS' and a['release_authorized'] is False,a
rec=dict(status='EXACT_C43_KC_PAYLOAD_DIRECT_JX_ENVELOPE_QA_ONLY',component='public',source_commit=os.environ['GITHUB_SHA'],origin=origin,origin_zip_sha256=pins[jx],origin_profile=op,target_profile=tp,target_tree_sha256=b.TREE(d),target_version=m['version'],target_file=name,target_sha256=H(new),original_kc_update_sha256=pins[ku],original_kc_clean_sha256=pins[kc],all_264_payload_files_unchanged=len(d)==264,protected_count=6,recovery_count=len([n for n in d if b.recovery(n)]),migration_count=13,production_authorized=False,delivery_authorized=False,native_acceptance='NOT_RUN')
(out/'source-receipt.json').write_bytes(b.J(rec))
source=json.loads(cl['resources/release-identity-v1.json'])['source']['canonical_tree_sha256']
contract=dict(schema='sokna-candidate-contract-v1',producer=dict(run_id='same_run',artifact='SCM-OPS-C46-KC-DIRECT-JX-EXACT-CANDIDATE'),component='public',source_authority=dict(approved_checkpoint='C43 accepted exact KC product bytes; C46 exact JX origin evidence only; native acceptance pending',source_sha256=source),packages=[dict(file=name,sha256=H(new),kind='public-update',component='public',version=m['version'])],supporting_files=[dict(file='source-receipt.json',sha256=H((out/'source-receipt.json').read_bytes()))],production_authorized=False)
(out/'candidate-contract.json').write_bytes(b.J(contract))
print('PASS exact JX origin, unchanged KC payload and backup profile, bounded update envelope',H(new))
