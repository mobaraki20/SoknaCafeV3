"""Bind existing exact 36C Clean to the existing C04/C07 acceptance harnesses.
No product rebuild; no release or source/production decision mutation.
"""
import hashlib,json,os,pathlib,runpy,sys,zipfile,subprocess
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest()
r=P(os.environ['RUNNER_TEMP']);base=r/'exact-public'
source=(base/'source-receipt.json').read_bytes();graw=(r/'gate/release-decision.json').read_bytes()
assert H(source)=='967310ad70458b8e16f95464e6076d23b9f4e21c8a928fe135583a8a4dfb8483'
assert H(graw)=='7b69c6327632a12cbe77adcd120a64e83fe3e1fe6caba2439900863fab34128d'
x=json.loads(source);g=json.loads(graw)
assert x['source_commit']=='4103282a087afdf0813d253fc5c4f87de3ed3579' and not x['delivery_authorized'] and not x['production_authorized']
assert g['factory_validated_same_zip'] and g['factory_gate_run_id']==g['producer_run_id']=='50326333842' and not g['production_authorized']
assert set(g['candidate_zip_sha256'])=={x['clean_sha256'],x['target_sha256']}
for key in ('clean','target'):
    p=base/x[key+'_file'];assert H(p.read_bytes())==x[key+'_sha256']
    with zipfile.ZipFile(p) as z:assert z.testzip() is None
q={'file':x['clean_file'],'sha256':x['clean_sha256'],'version':x['target_version'],'managed_tree':x['target_tree_sha256'],'migrations':x['migration_count']}
with zipfile.ZipFile(base/q['file']) as z:
    ident=json.loads(z.read('tools/clean-install-identity-v1.json'));assert ident['managed_tree_sha256']==q['managed_tree']
    assert 'config.php' not in z.namelist() and 'install.lock' not in z.namelist()
    assert len([n for n in z.namelist() if n.startswith('database/migrations/') and n.endswith('.sql')])==13
(r/'clean-input.json').write_text(json.dumps(q))
print('PASS immutable 36C Clean identity, source and same-ZIP gate',flush=True)
if '--static' in sys.argv:sys.exit(0)
assert os.getenv('GITHUB_ACTIONS')=='true' and os.getenv('RUNNER_ENVIRONMENT')=='github-hosted' and os.getenv('SOKNA_QA_DISPOSABLE')=='YES'
old=P(__file__).resolve().parents[1]
# Reuse C04's actual HTTP setup/pair/replay/exclusive-lease acceptance unchanged.
runpy.run_path(str(old/'public_clean_c04.py'),run_name='__main__')
(r/'clean-acceptance.json').rename(r/'c77-clean-api.json')
# C07 Apache acceptance takes a different receipt schema. Adapt its test-only input
# in memory; keep original source receipt on disk and all product bytes unchanged.
script=(old/'public_apache_ka_c07.py').read_text();a="build=json.loads((r/'exact-public/source-receipt.json').read_bytes())";b="build['source_commit']=='c456ac5293839f8952c1f8987c02ee591f9fbe5d' and build['source_delta']"
assert script.count(a)==script.count(b)==1
script=script.replace(a,"build="+repr({'packages':[dict(file=q['file'],kind='public-clean')],'clean_sha256':q['sha256'],'version':q['version'],'target_tree':q['managed_tree'],'source_commit':x['source_commit'],'source_delta':x['product_changes'],'delivery_authorized':False})).replace(b,"build['source_commit']=='4103282a087afdf0813d253fc5c4f87de3ed3579' and len(build['source_delta'])==12")
exec(compile(script,str(old/'public_apache_ka_c07.py'),'exec'),{'__name__':'__main__','__file__':str(old/'public_apache_ka_c07.py')})
(r/'clean-acceptance.json').rename(r/'c77-clean-apache.json')
assert H((base/'source-receipt.json').read_bytes())==H(source)
print('PASS exact 36C empty install, pairing and three Apache TLS layouts; no owner authorization',flush=True)
