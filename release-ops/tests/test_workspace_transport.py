"""Only new transport boundary; no existing product/acceptance tests are repeated."""
import copy
import hashlib
import json
import pathlib
import shutil
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import workspace_transport as w


class TransportTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = pathlib.Path(self.temp.name)
        self.request = self.root / w.REQUEST
        self.request.parent.mkdir(parents=True)
        self.contract = self.request.with_name('candidate.json')
        self.pkg = self.root / 'LOCAL-FUTURE-QA-NOT-INSTALL.zip'
        self.evidence = self.root / 'existing-evidence.zip'
        self.proof = b'{"scope":"synthetic transport fixture only"}\n'
        self.make_package()
        self.make_evidence()
        self.c = {'schema': 'sokna-candidate-contract-v1', 'component': 'local', 'production_authorized': False,
                  'producer': {'kind': 'workspace', 'run_id': None, 'artifact': None},
                  'source_authority': {'source_approved_for_release': False}, 'transport': None,
                  'packages': [{'component': 'local', 'kind': 'local-update', 'file': self.pkg.name,
                                'sha256': w.sha(self.pkg)}],
                  'supporting_files': [{'file': 'build.json', 'sha256': hashlib.sha256(self.proof).hexdigest()}]}
        self.q = {'mode': 'transport', 'contract_path': str(self.contract.relative_to(self.root)),
                  'contract_sha256': '', 'software_only_approved': True, 'production_authorized': False,
                  'draft_id': 100, 'draft_tag': 'sokna-workspace-candidate-fixture', 'package_asset_id': 101,
                  'evidence_asset_id': 102, 'evidence_name': self.evidence.name, 'evidence_sha256': w.sha(self.evidence)}
        self.write()
        self.release = self.metadata()
        self.out = self.root / 'out'

    def make_package(self, install=False):
        with zipfile.ZipFile(self.pkg, 'w') as z:
            z.writestr('release-set.json', json.dumps({'status': 'QA_ONLY_NOT_INSTALL', 'for_install': install,
                       'production_pass': False, 'signature': None}))
            z.writestr('artifacts/local/web.zip', b'synthetic transport fixture, not product')

    def make_evidence(self, extra='ignored.json', proof=None):
        with zipfile.ZipFile(self.evidence, 'w') as z:
            z.writestr('build.json', self.proof if proof is None else proof)
            z.writestr(extra, b'not a declared output')

    def write(self):
        self.contract.write_text(json.dumps(self.c))
        self.q['contract_sha256'] = w.sha(self.contract)
        self.request.write_text(json.dumps(self.q))

    def metadata(self):
        return {'id': 100, 'draft': True, 'tag_name': self.q.get('draft_tag', 'sokna-workspace-candidate-fixture'),
                'assets': [{'id': i, 'name': p.name, 'state': 'uploaded', 'size': p.stat().st_size,
                            'digest': 'sha256:' + w.sha(p)} for i, p in ((101, self.pkg), (102, self.evidence))]}

    def copy_asset(self, aid, dest):
        shutil.copyfile({101: self.pkg, 102: self.evidence}[aid], dest)

    def run_transfer(self, get_release=None, download=None):
        q, c = w.load_request(self.root)
        return w.transfer(q, c, self.out, get_release or (lambda _: self.release), download or self.copy_asset)

    def test_exact_byte_transfer_excludes_unregistered_attachments(self):
        r = self.run_transfer()
        self.assertEqual({x.name for x in self.out.iterdir()}, {self.pkg.name, 'build.json'})
        self.assertEqual((self.out / self.pkg.name).read_bytes(), self.pkg.read_bytes())
        self.assertEqual((self.out / 'build.json').read_bytes(), self.proof)
        self.assertFalse(r['rebuilt'] or r['built_inside_factory'] or r['factory_admitted'] or r['production_authorized'])

    def test_requires_draft_and_exact_asset_ids(self):
        for edit in (lambda r: r.update(draft=False), lambda r: r.update(id=999),
                     lambda r: r['assets'].append({'id': 103}), lambda r: r['assets'][0].update(id=999)):
            r = copy.deepcopy(self.release)
            edit(r)
            with self.subTest(release=r), self.assertRaises(ValueError):
                self.run_transfer(lambda _: r)
            self.assertFalse(self.out.exists())

    def test_wrong_provider_digest_rejected(self):
        self.release['assets'][0]['digest'] = 'sha256:' + '0'*64
        with self.assertRaisesRegex(ValueError, 'PROVIDER_ASSET_DIGEST_MISMATCH'):
            self.run_transfer()

    def test_wrong_download_bytes_rejected_even_without_provider_digest(self):
        self.release['assets'][0]['digest'] = None
        def bad(aid, dest):
            self.copy_asset(aid, dest)
            if aid == 101:
                b = dest.read_bytes(); dest.write_bytes(b'X' + b[1:])
        with self.assertRaisesRegex(ValueError, 'DRAFT_ASSET_BYTES_MISMATCH'):
            self.run_transfer(download=bad)

    def test_draft_state_rechecked_after_download(self):
        r = copy.deepcopy(self.release); r['draft'] = False
        seq = iter([self.release, r])
        with self.assertRaisesRegex(ValueError, 'DRAFT_ONLY_EXACT_RELEASE_REQUIRED'):
            self.run_transfer(lambda _: next(seq))

    def test_evidence_member_hash_required(self):
        self.make_evidence(proof=b'changed')
        self.q['evidence_sha256'] = w.sha(self.evidence); self.write(); self.release = self.metadata()
        with self.assertRaisesRegex(ValueError, 'EVIDENCE_BYTES_MISMATCH'):
            self.run_transfer()

    def test_evidence_path_rejected(self):
        self.make_evidence(extra='../private.json')
        self.q['evidence_sha256'] = w.sha(self.evidence); self.write(); self.release = self.metadata()
        with self.assertRaisesRegex(ValueError, 'EVIDENCE_ARCHIVE_PATH_OR_SYMLINK'):
            self.run_transfer()

    def test_installable_package_never_uploaded_by_transport(self):
        self.make_package(install=True)
        self.c['packages'][0]['sha256'] = w.sha(self.pkg); self.write(); self.release = self.metadata()
        with self.assertRaisesRegex(ValueError, 'NONINSTALLABLE_QA_PACKAGE_REQUIRED'):
            self.run_transfer()

    def test_explicit_approval_and_exact_committed_contract_required(self):
        self.q['software_only_approved'] = False; self.write()
        with self.assertRaisesRegex(ValueError, 'EXPLICIT_SOFTWARE_ONLY'):
            w.load_request(self.root)
        self.q['software_only_approved'] = True; self.write()
        self.contract.write_text('{}')
        with self.assertRaisesRegex(ValueError, 'CONTRACT_SHA_MISMATCH'):
            w.load_request(self.root)

    def test_admit_mode_requires_transport_not_a_fabricated_builder_origin(self):
        self.q = {k: self.q[k] for k in ('contract_path', 'contract_sha256', 'software_only_approved', 'production_authorized')}
        self.q['mode'] = 'admit'; self.write()
        with self.assertRaisesRegex(ValueError, 'REAL_TRANSPORT_RUN_AND_ARTIFACT_REQUIRED'):
            w.load_request(self.root)
        self.c['transport'] = {'run_id': 500, 'artifact_id': 501, 'artifact': w.ARTIFACT}; self.write()
        _, c = w.load_request(self.root)
        self.assertIsNone(c['producer']['run_id'])  # fixture IDs are not independently authenticated here
        self.c['producer']['run_id'] = 500; self.write()
        with self.assertRaisesRegex(ValueError, 'WORKSPACE_BUILD_ORIGIN_REQUIRED'):
            w.load_request(self.root)


if __name__ == '__main__':
    unittest.main(verbosity=2)
