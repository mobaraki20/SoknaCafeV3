#!/usr/bin/env python3
"""Verify the archived R268 receipt's contract, not the absent ZIP bytes."""
import json
from pathlib import Path
root=Path(__file__).resolve().parent
s=json.loads((root/'external-public-r268-provenance.json').read_text())
r=json.loads((root/'external-public-r268-recovered-byte-proof-20261203.json').read_text())
assert r['schema']=='sokna-recovered-historical-byte-proof-v1'
assert r['original_run_id']==s['producer']['run_id']==44025587468
assert s['factory']['invoked_by_producer'] is False
assert s['factory']['run_id'] is None
assert s['factory']['exact_zip_qualified_by_factory'] is False
assert r['factory_used'] is r['release_authorized'] is s['production_authorized'] is False
assert s['field_acceptance']['actual_host_activation']==r['field_acceptance']=='NOT_RUN'
assert r['original_actions_artifact_available'] is False
assert r['full_archive_sha_and_manifest_verified'] is True
assert len(r['steps'])==len(s['required_install_order'])==2
for expected,observed in zip(s['required_install_order'],r['steps']):
    for a,b in [('name','file'),('sha256','sha256'),('version','version'),('target_tree_sha256','managed_tree_sha256'),('baseline_version','baseline_version'),('baseline_tree_sha256','baseline_tree_sha256'),('migrations','migrations'),('managed_files','managed_files')]:
        assert expected[a]==observed[b],(a,b)
    assert observed['qa_only'] is True and observed['protected_recovery_unchanged'] is True
assert [x['migrations'] for x in r['steps']]==[8,11]
assert r['steps'][0]['managed_tree_sha256']==r['steps'][1]['baseline_tree_sha256']
assert r['offline_manifest_sha256']=='1be6864f3159178f8307e6fb752bae1488d097f039fadce2fd8be35567d03918'
print('PASS RECORDED_R268_RECEIPT_CONTRACT_ONLY__NO_ZIP_REPLAY__NO_RELEASE_AUTHORIZATION')
