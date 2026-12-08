#!/usr/bin/env python3
"""Transfer explicitly approved Workspace QA bytes from a GitHub Draft to Actions.

This is transport only, not a builder or acceptance gate. The original shared
registered-candidate factory performs admission in a separate run. No private
source/origin, operational data or unregistered attachment is exported.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import re
import shutil
import stat
import subprocess
import tempfile
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
REQUEST = 'release-ops/workspace-transport/request.json'
REPO = 'mobaraki20/SoknaCafeV3'
BRANCH = 'refs/heads/qa/local-public-field-ux-20261202'
ARTIFACT = 'SOKNA-WORKSPACE-EXACT-LOCAL-UPDATE-QA-NOT-INSTALL'
MAX_PACKAGE = 512 * 1024**2
MAX_EVIDENCE = 16 * 1024**2
MAX_TEXT = 1024**2
NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,199}')
HEX = re.compile(r'[0-9a-f]{64}')
PATH = re.compile(r'release-ops/workspace-transport/[A-Za-z0-9][A-Za-z0-9_.-]{0,150}\.json')


def require(ok, code):
    if not ok:
        raise ValueError(code)


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def is_sha(value):
    return isinstance(value, str) and HEX.fullmatch(value) is not None


def is_id(value):
    return type(value) is int and 0 < value < 10**19


def is_name(value):
    return isinstance(value, str) and NAME.fullmatch(value) is not None


def json_file(path):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size <= MAX_TEXT,
            'SMALL_REGULAR_JSON_REQUIRED')
    data = json.loads(path.read_bytes())
    require(isinstance(data, dict), 'JSON_OBJECT_REQUIRED')
    return data


def load_request(root):
    q = json_file(root / REQUEST)
    common = {'mode', 'contract_path', 'contract_sha256', 'software_only_approved', 'production_authorized'}
    mode = q.get('mode')
    extra = {'draft_id', 'draft_tag', 'package_asset_id', 'evidence_asset_id', 'evidence_name',
             'evidence_sha256'} if mode == 'transport' else set()
    require(mode in ('transport', 'admit') and set(q) == common | extra, 'REQUEST_FIELDS')
    require(q['software_only_approved'] is True and q['production_authorized'] is False,
            'EXPLICIT_SOFTWARE_ONLY_QA_APPROVAL_REQUIRED')
    require(isinstance(q['contract_path'], str) and PATH.fullmatch(q['contract_path'])
            and q['contract_path'] != REQUEST and is_sha(q['contract_sha256']), 'CONTRACT_PATH_OR_PIN')
    p = root / q['contract_path']
    require(p.resolve().is_relative_to((root / 'release-ops/workspace-transport').resolve()), 'CONTRACT_PATH_ESCAPE')
    c = json_file(p)
    require(sha(p) == q['contract_sha256'], 'CONTRACT_SHA_MISMATCH')
    require(c.get('schema') == 'sokna-candidate-contract-v1' and c.get('component') == 'local'
            and c.get('production_authorized') is False, 'WORKSPACE_LOCAL_UPDATE_QA_ONLY')
    producer = c['producer']
    require(producer.get('kind') == 'workspace' and producer.get('run_id') is None
            and producer.get('artifact') is None, 'WORKSPACE_BUILD_ORIGIN_REQUIRED')
    require(c['source_authority'].get('source_approved_for_release') is False, 'SOURCE_RELEASE_NOT_AUTHORIZED')
    packages = c['packages']
    require(isinstance(packages, list) and len(packages) == 1, 'ONE_LOCAL_UPDATE_REQUIRED')
    pkg = packages[0]
    require(pkg['component'] == 'local' and pkg['kind'] == 'local-update'
            and is_name(pkg['file']) and pkg['file'].endswith('.zip') and is_sha(pkg['sha256']), 'PACKAGE_IDENTITY')
    supporting = c['supporting_files']
    require(isinstance(supporting, list) and 1 <= len(supporting) <= 20, 'SUPPORTING_FILE_COUNT')
    require(all(set(s) == {'file', 'sha256'} and is_name(s['file']) and s['file'].endswith(('.json', '.md', '.txt'))
                and is_sha(s['sha256']) for s in supporting), 'SUPPORTING_FILE_PINS')
    require(len({s['file'] for s in supporting}) == len(supporting), 'DUPLICATE_SUPPORTING_FILE')
    if mode == 'transport':
        require(c.get('transport') is None, 'ORIGINAL_WORKSPACE_CONTRACT_MUST_REMAIN_UNBOUND')
        require(all(is_id(q[k]) for k in ('draft_id', 'package_asset_id', 'evidence_asset_id'))
                and q['package_asset_id'] != q['evidence_asset_id'], 'DRAFT_ASSET_IDS_REQUIRED')
        require(is_name(q['draft_tag']) and q['draft_tag'].startswith('sokna-workspace-candidate-'), 'DRAFT_TAG_REQUIRED')
        require(is_name(q['evidence_name']) and q['evidence_name'].endswith('.zip')
                and q['evidence_name'] != pkg['file'] and is_sha(q['evidence_sha256']), 'EVIDENCE_ARCHIVE_PIN_REQUIRED')
    else:
        t = c.get('transport')
        require(isinstance(t, dict) and set(t) == {'run_id', 'artifact', 'artifact_id'}
                and is_id(t['run_id']) and is_id(t['artifact_id']) and t['artifact'] == ARTIFACT,
                'REAL_TRANSPORT_RUN_AND_ARTIFACT_REQUIRED')
    return q, c


def expected_assets(q, c, release):
    require(release['id'] == q['draft_id'] and release['draft'] is True
            and release['tag_name'] == q['draft_tag'], 'DRAFT_ONLY_EXACT_RELEASE_REQUIRED')
    pkg = c['packages'][0]
    pins = {q['package_asset_id']: (pkg['file'], pkg['sha256'], MAX_PACKAGE),
            q['evidence_asset_id']: (q['evidence_name'], q['evidence_sha256'], MAX_EVIDENCE)}
    assets = release['assets']
    require(isinstance(assets, list) and len(assets) == len(pins)
            and {a['id'] for a in assets} == set(pins), 'DRAFT_EXACT_TWO_ASSETS_REQUIRED')
    out = {}
    for a in assets:
        n, digest, limit = pins[a['id']]
        require(a['name'] == n and a['state'] == 'uploaded' and type(a['size']) is int
                and 0 < a['size'] <= limit, 'ASSET_NAME_STATE_OR_SIZE')
        # Provider digest, when available, is additional evidence; byte hash is mandatory.
        require(a.get('digest') in (None, '', 'sha256:' + digest), 'PROVIDER_ASSET_DIGEST_MISMATCH')
        out[a['id']] = (n, digest, a['size'])
    return out


def transfer(q, c, out, get_release, download_asset):
    """Use pinned asset IDs only, GET only. Upload caller receives exactly allowed files."""
    require(q['mode'] == 'transport' and not out.exists(), 'FRESH_TRANSPORT_OUTPUT_REQUIRED')
    pins = expected_assets(q, c, get_release(q['draft_id']))
    with tempfile.TemporaryDirectory(prefix='sokna-draft-transport-') as tmp:
        tmp = pathlib.Path(tmp)
        for aid, (name, digest, size) in pins.items():
            dest = tmp / name
            download_asset(aid, dest)
            require(dest.is_file() and not dest.is_symlink() and dest.stat().st_size == size
                    and sha(dest) == digest, 'DRAFT_ASSET_BYTES_MISMATCH:' + name)
        require(expected_assets(q, c, get_release(q['draft_id'])) == pins, 'DRAFT_CHANGED_DURING_TRANSFER')
        package = tmp / c['packages'][0]['file']
        # Scope guard only. Full admission is performed by the unchanged shared factory.
        with zipfile.ZipFile(package) as z:
            require(z.namelist().count('release-set.json') == 1
                    and z.getinfo('release-set.json').file_size <= MAX_TEXT, 'LOCAL_RELEASE_SET_REQUIRED')
            m = json.loads(z.read('release-set.json'))
            require(m.get('status') == 'QA_ONLY_NOT_INSTALL' and m.get('for_install') is False
                    and m.get('production_pass') is False and m.get('signature') is None,
                    'NONINSTALLABLE_QA_PACKAGE_REQUIRED')
        selected = {}
        with zipfile.ZipFile(tmp / q['evidence_name']) as z:
            infos = z.infolist()
            require(len(infos) <= 100 and len({i.filename for i in infos}) == len(infos)
                    and sum(i.file_size for i in infos) <= MAX_EVIDENCE, 'EVIDENCE_ARCHIVE_LIMIT')
            for i in infos:
                require(is_name(i.filename) and not i.is_dir() and stat.S_IFMT(i.external_attr >> 16) != stat.S_IFLNK,
                        'EVIDENCE_ARCHIVE_PATH_OR_SYMLINK')
            for s in c['supporting_files']:
                i = z.getinfo(s['file'])
                require(i.file_size <= MAX_TEXT, 'EVIDENCE_FILE_SIZE')
                b = z.read(i)
                require(hashlib.sha256(b).hexdigest() == s['sha256'], 'EVIDENCE_BYTES_MISMATCH:' + s['file'])
                selected[s['file']] = b
        out.mkdir(parents=True, mode=0o700)
        shutil.copyfile(package, out / package.name)
        for name, raw in selected.items():
            (out / name).write_bytes(raw)
        expected = {p['file']: p['sha256'] for p in c['packages'] + c['supporting_files']}
        require({p.name: sha(p) for p in out.iterdir()} == expected, 'OUTPUT_EXACT_BYTES_MISMATCH')
        return {'draft_id': q['draft_id'], 'draft_tag': q['draft_tag'], 'asset_ids': sorted(pins),
                'copied_sha256': expected, 'producer_kind': 'workspace', 'rebuilt': False,
                'built_inside_factory': False, 'factory_admitted': False, 'production_authorized': False}


def github_get(path):
    return ['gh', 'api', '--hostname', 'github.com', '--method', 'GET', 'repos/' + REPO + '/' + path]


def main():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument('action', choices=['resolve', 'transfer'])
    a.add_argument('--out', type=pathlib.Path)
    args = a.parse_args()
    require(os.environ.get('GITHUB_ACTIONS') == 'true' and os.environ.get('GITHUB_EVENT_NAME') == 'push'
            and os.environ.get('GITHUB_REPOSITORY') == REPO and os.environ.get('GITHUB_REF') == BRANCH,
            'TRUSTED_WORKING_BRANCH_PUSH_ONLY')
    q, c = load_request(ROOT)
    if args.action == 'resolve':
        t = c.get('transport') or {}
        values = {'mode': q['mode'], 'contract_path': q['contract_path'],
                  'run_id': str(t.get('run_id', '')), 'artifact': t.get('artifact', '')}
        with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as f:
            for k, v in values.items():
                f.write(k + '=' + v + '\n')
        return
    require(args.out is not None, 'OUTPUT_REQUIRED')
    def get_release(rid):
        return json.loads(subprocess.check_output(github_get('releases/' + str(rid)), timeout=30))
    def download_asset(aid, path):
        with path.open('xb') as f:
            subprocess.run(github_get('releases/assets/' + str(aid)) + ['-H', 'Accept: application/octet-stream'],
                           stdout=f, check=True, timeout=180)
    result = transfer(q, c, args.out, get_release, download_asset)
    result['transport_run_id'] = os.environ['GITHUB_RUN_ID']
    result['contract_sha256'] = q['contract_sha256']
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
