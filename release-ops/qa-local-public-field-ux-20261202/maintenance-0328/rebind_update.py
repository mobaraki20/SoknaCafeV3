#!/usr/bin/env python3
"""Rebind only the quarantined Local Update envelope to the actual SQL catalog.
The original factory Web ZIP is copied, never rebuilt. No install flags changed."""
import hashlib,io,json,pathlib,zipfile,sys
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
J=lambda v:(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
OLD='edc3d9c2867c384f26b37883509d2c4ac736769dfeae88ae3a193efd089c96f4'
WEB='246ee20bc2e6e9ef9263056b10c87a89be70a34005432736323e9a37d7588b59'
PIN='21d3648a3e4d350642426161e296db07b81f6ba748bbe98635bc5becc9231e9b'
FP='migration-ledger-sha256-v1:189ba1c5e62d07b4ed949f92b9e611bd17b505a664551afcad694928afb03a1b'
NAME='LOCAL-231HG-HB-GF-UPDATE-0328-QA-NOT-INSTALL.zip'
ART='SOKNA-231HG-MIGRATION-CONTRACT-REBOUND-QA-NOT-INSTALL'
def build(src,out):
    old=(src/'LOCAL-231HG-HB-GF-UPDATE-QA-NOT-INSTALL.zip').read_bytes()
    assert H(old)==OLD
    with zipfile.ZipFile(io.BytesIO(old)) as z:
        assert set(z.namelist())=={'release-set.json','artifacts/local/web.zip'} and z.testzip() is None
        m=json.loads(z.read('release-set.json')); web=z.read('artifacts/local/web.zip')
    assert H(web)==WEB==H((src/'LOCAL-231HG-CLEAN-WEB-QA-NOT-INSTALL.zip').read_bytes())
    pins=(src/'source-pins.json').read_bytes();assert H(pins)==PIN
    assert m['for_install'] is False and m['production_pass'] is False and m['signature'] is None
    assert m['status']=='QA_ONLY_NOT_INSTALL'
    with zipfile.ZipFile(io.BytesIO(web)) as z:
        d={P(n).stem:H(z.read(n)) for n in z.namelist() if n.startswith('database/migrations/') and n.endswith('.sql')}
        assert len(d)==94 and all(d[n]=='1ca5e8ffdb745a25f4493e34353f99953205d03e1eb6646062b907ccb5cf33b0' for n in ('0079_cafe_staff_initial_accounts','0081_mohammad_buyer_inventory_expenses'))
    fp='migration-ledger-sha256-v1:'+H(''.join(n+'\0'+h+'\n' for n,h in sorted(d.items())).encode())
    assert fp==FP and m['targets']['local']['schema_fingerprint']=='migration-ledger-sha256-v1:d326a7a833e62b0854bc17daa94b8d93e8fa3d660de0ec0308415958dd7cde48'
    assert {x['local']['schema_fingerprint'] for x in m['supported_baselines']}=={'migration-ledger-sha256-v1:d326a7a833e62b0854bc17daa94b8d93e8fa3d660de0ec0308415958dd7cde48','migration-ledger-sha256-v1:8e9a6b529c19fe238cec877c1214f3f1b23a2ddd37c5463a45eb9fe5385edf88'}
    m['targets']['local']['schema_fingerprint']=fp
    m['requirements'].update(maintenance_supervisor_min='0.3.28',update_engine_min='0.3.28')
    m.update(sequence=202612040003,created_at='2026-12-04T07:15:00Z')
    m['qa_notes'].update(supersedes_quarantined_outer_sha256=OLD,qualification_scope='Exact 231hg Web unchanged; corrected actual migration catalog identity; requires 0.3.28 retirement-aware Maintenance, native/field acceptance NOT RUN')
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
        for n,b in sorted({'release-set.json':J(m),'artifacts/local/web.zip':web}.items()):
            i=zipfile.ZipInfo(n,(2026,12,4,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.create_system=3;i.external_attr=0o100644<<16;z.writestr(i,b)
    raw=buf.getvalue()
    with zipfile.ZipFile(io.BytesIO(raw)) as z:assert z.read('artifacts/local/web.zip')==web
    receipt={'status':'QA_OUTER_CONTRACT_CORRECTED','old_update_sha256':OLD,'new_update_sha256':H(raw),'web_sha256':WEB,'schema_fingerprint':FP,'engine_min':'0.3.28','production_authorized':False,'native_acceptance':'NOT_RUN','clean_bytes_unchanged':True}
    rec=J(receipt)
    contract={'schema':'sokna-candidate-contract-v1','component':'local','producer':{'run_id':'same_run','artifact':ART},'source_authority':{'approved_checkpoint':'231hg-owner-approved-account-seed-removal-QA-only-envelope-corrected','source_sha256':PIN},'packages':[{'file':NAME,'sha256':H(raw),'component':'local','kind':'local-update','version':m['targets']['local']['version']}],'supporting_files':[{'file':'source-pins.json','sha256':PIN},{'file':'migration-contract-receipt.json','sha256':H(rec)}],'production_authorized':False}
    out.mkdir(exist_ok=False)
    for n,b in ((NAME,raw),('source-pins.json',pins),('migration-contract-receipt.json',rec),('candidate-contract.json',J(contract))):(out/n).write_bytes(b)
    print(json.dumps(receipt,sort_keys=True))
if __name__=='__main__':build(P(sys.argv[1]),P(sys.argv[2]))
