"""Candidate gate: real ZIP vs claimed source/run, no false install/Factory proof."""
import hashlib
import io
import json
import pathlib
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from candidate_admission import inspect
from audit import sha, tree, PUBLIC_RUNTIME_POLICY
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'qa-local-public-field-ux-20261202'/'native-qa-plan'))
from check_native_qa_plan import review_update_input


def enc(x):
    return (json.dumps(x, sort_keys=True, separators=(",", ":"))+"\n").encode()


def zip_bytes(items):
    raw=io.BytesIO()
    with zipfile.ZipFile(raw,"w",zipfile.ZIP_DEFLATED) as z:
        for k,v in sorted(items.items()):
            z.writestr(k,v)
    return raw.getvalue()


class CandidateIntakeTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=pathlib.Path(self.temp.name)
        self.artifacts=self.root/"original-producer-zip"
        self.artifacts.mkdir()
        self.path=self.root/"contract.json"
        self.version="3.0.0-g3.6-workspace.35zz-r999-static-qa"
        code=b"<?php final class EmergencyOwnerCandidate {}\n"
        files={
            "VERSION.txt":(self.version+"\n").encode(),
            "src/Update/EmergencyOwnerCandidate.php":code,
            "src/Update/emergency-owner-v1.json":
                enc({"release_version":self.version,"sha256":sha(code)}),
            "assets/product-ui.css":b"/* test */",
        }
        m={"format":"sokna-component-package-v1","schema_version":1,
           "component":"public-edge","version":self.version,
           "contracts":{"public_managed_tree_policy":PUBLIC_RUNTIME_POLICY},
           "target_managed_tree_sha256":tree({k:(sha(v),len(v)) for k,v in files.items()}),
           "compatibility":{"supported_baselines":[{"version":"3.0.0-old",
                                                      "managed_tree_sha256":"a"*64}]},
           "files":[{"path":k,"sha256":sha(v),"size":len(v)} for k,v in sorted(files.items())]}
        self.package=self.artifacts/"public-new.zip"
        self.package.write_bytes(zip_bytes({
            "manifest.json":enc(m), **{"payload/"+k:v for k,v in files.items()}
        }))
        self.contract={
            "schema":"sokna-candidate-contract-v1",
            "producer":{"run_id":123456,"artifact":"PUBLIC-NEW-ARTIFACT"},
            "component":"public","source_authority":{
                "approved_checkpoint":"workspace-r999-reviewed-by-owner",
                "source_sha256":"b"*64},
            "packages":[{"file":self.package.name,"sha256":sha(self.package.read_bytes()),
                         "component":"public","kind":"public-update","version":self.version}],
            "production_authorized":False,
        }
        self.write()

    def tearDown(self):
        self.temp.cleanup()

    def write(self):
        self.path.write_text(json.dumps(self.contract))

    def check(self,run="123456",artifact="PUBLIC-NEW-ARTIFACT",gate="123456"):
        return inspect(self.path,self.artifacts,run,artifact,gate)


    def test_registered_public_profile_requires_exact_sql_and_no_table_loss(self):
        sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'qa-local-public-field-ux-20261202'/'public-exact-ci'))
        from prepare_transition_origin import preservation_contract
        def files(sql,tables):
            return {**{'database/migrations/'+n+'.sql':v for n,v in sql.items()},
                    'resources/public-db-backup-profile-v1.json':enc({'format':'sokna-public-db-backup-profile-v1','sql_sha256':{n:sha(v) for n,v in sql.items()},'tables':tables})}
        a={'0001_test':b'CREATE TABLE x(id INT);'}
        old=files(a,['schema_migrations','guest_publish_revisions','x'])
        target=files(a|{'0002_test':b'CREATE TABLE y(id INT);'},['schema_migrations','guest_publish_revisions','x','y'])
        op,tp=preservation_contract(old,target)
        self.assertEqual(len(op['migrations']),1)
        self.assertEqual(len(tp['migrations']),2)
        self.assertEqual(set(tp['tables'])-set(op['tables']),{'y'})
        with self.assertRaisesRegex(ValueError,'PREVIOUS_SQL_NOT_IMMUTABLE_PREFIX'):
            preservation_contract(old,files({'0001_test':b'SELECT 1;'},op['tables']))
        with self.assertRaisesRegex(ValueError,'TARGET_TABLE_REMOVAL'):
            preservation_contract(old,files(a,['schema_migrations','guest_publish_revisions']))
        with self.assertRaisesRegex(ValueError,'NEW_DESTRUCTIVE_SQL'):
            preservation_contract(old,files(a|{'0002_test':b'DROP TABLE x;'},op['tables']))


    def test_registered_public_plan_actual_builder_two_origins_and_original_bytes(self):
        import subprocess,shutil
        from test_audit import ReleaseAudit
        sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'qa-local-public-field-ux-20261202'/'public-exact-ci'))
        from prepare_transition_origin import registered_input,registered_cases
        f=ReleaseAudit();f.setUp()
        try:
            root=pathlib.Path(__file__).resolve().parents[1];builder=root/'qa-local-public-field-ux-20261202/public-35jv-private-pair/build_public_qa_pair.py'
            source,cp,active,reg=f.public_registered_clean_source()
            def cmd(mode,version,out):
                return [sys.executable,str(builder),mode,'--source',str(source),'--checkpoint',cp,'--version',version,'--out',str(out),'--active',str(active),'--register',str(reg)]
            entries=[]
            for code in ('35za','35zb'):
                version='3.0.0-g3.6-workspace.'+code+'-native-plan-qa';out=f.dir/code
                subprocess.run(cmd('--clean-from-source',version,out),check=True,capture_output=True)
                r=json.loads((out/'factory-build-receipt.json').read_bytes());p=f.dir/r['clean_file'];shutil.copyfile(out/r['clean_file'],p)
                entries.append(dict(file=p.name,sha256=r['clean_sha256'],source_archive_sha256=r['clean_sha256'],origin='full',identity=dict(version=version,managed_tree_sha256=r['tree']),evidence=[]))
            catalog=f.dir/'origins.json';catalog.write_bytes(enc(dict(entries=entries,synthetic_only=True,production_authorized=False)));pin=sha(catalog.read_bytes())
            source,cp,active,reg=f.public_registered_clean_source(append_migration=True)
            out=f.dir/'target';version='3.0.0-g3.6-workspace.35zq-native-plan-qa'
            subprocess.run(cmd('--update-from-source',version,out)+['--origin-catalog',str(catalog),'--origin-catalog-sha256',pin],check=True,capture_output=True)
            build=out/'factory-build-receipt.json';r=json.loads(build.read_bytes());target=out/r['update_file'];digest=r['update_sha256']
            contract=out/'candidate-contract.json'
            contract.write_bytes(enc(dict(schema='sokna-candidate-contract-v1',component='public',producer=dict(run_id='same_run',artifact='SYNTHETIC'),
                 source_authority=dict(approved_checkpoint=cp,source_sha256=sha(source.read_bytes())),packages=[dict(file=target.name,sha256=digest,version=version,component='public',kind='public-update')],
                 supporting_files=[dict(file=build.name,sha256=sha(build.read_bytes()))],production_authorized=False)))
            gate=inspect(contract,out,'123456','SYNTHETIC','123456')
            self.assertTrue(gate['factory_validated_exact_bytes'],gate)
            p=out/'gate.json';p.write_bytes(enc(gate))
            args=(target,digest,p,sha(p.read_bytes()),catalog,pin,build,sha(build.read_bytes()))
            with self.assertRaisesRegex(ValueError,'REGISTERED_ORIGIN_CATALOG_SCOPE'):
                registered_input(*args)
            plan=registered_input(*args,allow_synthetic=True)
            selection=registered_cases(plan)
            self.assertEqual(len(selection['required_cases']),4)
            self.assertEqual(selection['reused_cases'],[])
            self.assertFalse(plan['production_authorized'])
            self.assertTrue(all(x['target_migrations']==2 and x['migrations']==1 for x in plan['origins']))
            self.assertEqual(sha(target.read_bytes()),digest)
            # Mismatched and non-Native receipts never remove a required route.
            self.assertEqual(registered_cases(plan,[dict(receipt=gate,original_actions_artifact_verified=True)])['required_cases'],selection['required_cases'])
        finally:f.tearDown()


    def test_local_dossier_rejects_case_plan_for_different_target_before_evidence(self):
        from test_audit import ReleaseAudit
        from qa_candidate import review_local_dossier
        f=ReleaseAudit();f.setUp()
        try:
            def files_edit(files):
                files['database/migrations/0001_test.sql']=b'CREATE TABLE x(id INT);'
                inventory=json.loads(files['resources/local-managed-files-v1.json'])
                inventory['files']=sorted(files);files['resources/local-managed-files-v1.json']=enc(inventory)
            def edit(m):
                m['targets']['local']['migration_head']='0001_test'
                m['status']='QA_ONLY_NOT_INSTALL';m['signature']=None
            p=f.local(edit=edit,files_edit=files_edit)
            candidate=p.read_bytes()
            with zipfile.ZipFile(io.BytesIO(candidate)) as z:web=z.read('artifacts/local/web.zip')
            members={'candidate/fixture.zip':candidate,'review/evidence-index.json':enc([])}
            manifest=dict(format='sokna-QA-delivery-inventory-v1',component='local-update',operator_package_created=False,
                 production_authorized=False,actual_panel_activation_tested=False,candidate_sha256=sha(candidate),web_sha256=sha(web),
                 files={k:{'sha256':sha(v),'bytes':len(v)} for k,v in members.items()})
            raw=zip_bytes(members|{'DELIVERY-MANIFEST.json':enc(manifest)})
            plan=enc(dict(schema='sokna-native-qa-plan-v1',production_authorized=False,execution_scope='DISPOSABLE_QA_ONLY',
                 repository='mobaraki20/SoknaCafeV3',local=dict(candidate=dict(update_sha256='0'*64))))
            with self.assertRaisesRegex(ValueError,'REVIEW_CASE_PLAN_SHA'):
                review_local_dossier(raw,sha(raw),'0.3.29','a'*64,'b'*64,plan,'0'*64)
            with self.assertRaisesRegex(ValueError,'REVIEW_PLAN_TARGET'):
                review_local_dossier(raw,sha(raw),'0.3.29','a'*64,'b'*64,plan,sha(plan))
        finally:f.tearDown()

    def test_valid_generic_candidate_is_only_static_qa_and_host_blocked(self):
        r=self.check()
        self.assertEqual(r["status"],"QA_EXACT_BYTES_PASS_FIELD_AND_SOURCE_APPROVAL_BLOCKED",r)
        self.assertTrue(r["factory_validated_exact_bytes"])
        self.assertTrue(r["built_inside_factory"])
        self.assertFalse(r["production_authorized"])
        self.assertFalse(r["source_approved"])
        self.assertEqual(r["database_migration_path"],"NOT_PROVEN_BY_STATIC_AUDIT")
        self.assertEqual(len(r["package_inputs"]),1)
        entry=r["package_inputs"][0]
        self.assertEqual(entry["sha256"],sha(self.package.read_bytes()))
        self.assertEqual(entry["version"],self.version)
        self.assertEqual(entry["declared_update_contract"]["baseline_qualification"],"NOT_PROVEN_BY_STATIC_AUDIT")
        self.assertFalse(entry["declared_update_contract"]["production_authorized"])

    def test_native_input_review_uses_exact_manifest_and_pinned_candidate_receipt(self):
        digest=sha(self.package.read_bytes())
        report=self.check()
        raw=enc(report)
        standalone=review_update_input(self.package,digest,"public-update")
        matched=review_update_input(self.package,digest,"public-update",raw,sha(raw))
        self.assertEqual(standalone["package_input"],report["package_inputs"][0])
        self.assertEqual(matched["package_input"],standalone["package_input"])
        self.assertEqual(matched["receipt_match"],"PINNED_RECEIPT_MATCHES_CURRENT_STATIC_AUDIT")
        self.assertFalse(matched["factory_provenance_independently_verified"])
        self.assertFalse(matched["source_authority_verified"])
        self.assertFalse(matched["native_tests_executed"])
        self.assertFalse(matched["production_authorized"])
        self.assertEqual(matched["native_case_selection"],"NOT_PERFORMED")
        self.assertEqual(matched["package_input"]["declared_update_contract"]["baseline_qualification"],"NOT_PROVEN_BY_STATIC_AUDIT")

    def test_native_input_review_rejects_mismatched_hash_kind_and_receipt(self):
        digest=sha(self.package.read_bytes())
        report=self.check()
        raw=enc(report)
        for args in [
            (self.package,"0"*64,"public-update"),
            (self.package,digest,"local-update"),
            (self.package,digest,"public-update",raw),
            (self.package,digest,"public-update",raw,"0"*64),
        ]:
            with self.subTest(args=args[1:3]),self.assertRaises(ValueError):
                review_update_input(*args)
        report["package_inputs"][0]["declared_update_contract"]["target_identity"]["managed_tree_sha256"]="0"*64
        changed=enc(report)
        with self.assertRaisesRegex(ValueError,"UPDATE_INPUT_RECEIPT_CONTRACT_MISMATCH"):
            review_update_input(self.package,digest,"public-update",changed,sha(changed))
        report=self.check()
        report["production_authorized"]=True
        forged=enc(report)
        with self.assertRaisesRegex(ValueError,"UPDATE_INPUT_RECEIPT_SCOPE"):
            review_update_input(self.package,digest,"public-update",forged,sha(forged))

    def test_native_input_review_local_needs_no_public_or_historical_plan(self):
        from test_audit import ReleaseAudit
        fixture=ReleaseAudit()
        fixture.setUp()
        try:
            def edit(m):
                m["requirements"]={"maintenance_supervisor_min":"0.8.1","update_engine_min":"0.9.2"}
                base=m["supported_baselines"][0]["local"].copy()
                base.update(version="future-origin-3",release_id="new-origin",managed_tree_sha256="b"*64)
                m["supported_baselines"].append({"local":base})
            package=fixture.local(edit=edit)
            result=review_update_input(package,sha(package.read_bytes()),"local-update")
            d=result["package_input"]["declared_update_contract"]
            self.assertEqual(len(d["declared_baseline_identities"]),2)
            self.assertEqual(d["declared_component_minimums"],{"maintenance_supervisor_min":"0.8.1","update_engine_min":"0.9.2"})
            self.assertEqual(result["exact_maintenance_pair_qualification"],"NOT_RUN_BY_THIS_REVIEW")
            self.assertEqual(result["receipt_match"],"NOT_SUPPLIED")
            self.assertFalse(result["production_authorized"])
        finally:
            fixture.tearDown()

    def test_native_input_review_cannot_write_runner_output(self):
        import subprocess
        target=self.root/"runner-output.txt"
        script=pathlib.Path(sys.modules["check_native_qa_plan"].__file__)
        child=subprocess.run([sys.executable,str(script),"review-update-input",str(self.package),
                              sha(self.package.read_bytes()),"public-update","--github-output",str(target)],
                             capture_output=True)
        self.assertNotEqual(child.returncode,0)
        self.assertFalse(target.exists())

    def test_external_producer_can_pass_shared_gate_but_not_be_called_built_inside(self):
        r=self.check(gate="77777")
        self.assertTrue(r["factory_gate_used"])
        self.assertTrue(r["factory_validated_exact_bytes"])
        self.assertFalse(r["built_inside_factory"])

    def test_future_candidate_missing_universal_contract_is_blocked_by_factory(self):
        with zipfile.ZipFile(self.package) as z:
            files={n:z.read(n) for n in z.namelist()}
        m=json.loads(files["manifest.json"])
        del m["contracts"]
        files["manifest.json"]=enc(m)
        self.package.write_bytes(zip_bytes(files))
        self.contract["packages"][0]["sha256"]=sha(self.package.read_bytes())
        self.write()
        r=self.check()
        self.assertFalse(r["factory_validated_exact_bytes"],r)
        self.assertIn("PUBLIC_UNIVERSAL_OWNERSHIP_POLICY_REQUIRED",r["errors"][0])

    def test_wrong_sha_refused(self):
        self.contract["packages"][0]["sha256"]="0"*64
        self.write()
        r=self.check()
        self.assertFalse(r["factory_validated_exact_bytes"])
        self.assertIn("EXACT_ZIP_SHA_MISMATCH",r["errors"][0])

    def test_mismatched_producer_run_id_refused(self):
        r=self.check(run="123457")
        self.assertIn("PRODUCER_RUN_ID_NOT_PINNED",r["errors"][0])

    def test_mismatched_artifact_name_refused(self):
        r=self.check(artifact="OTHER-ARTIFACT")
        self.assertIn("ARTIFACT_NAME_NOT_PINNED",r["errors"][0])

    def test_extra_file_in_original_producer_artifact_refused(self):
        (self.artifacts/"other.zip").write_bytes(b"do not silently add")
        self.assertIn("ARTIFACT_CONTAINS_MISSING_OR_UNDECLARED_FILES",self.check()["errors"][0])

    def test_missing_approved_source_checkpoint_refused(self):
        self.contract["source_authority"]["approved_checkpoint"]=""
        self.write()
        self.assertIn("SOURCE_APPROVAL_CHECKPOINT_REQUIRED",self.check()["errors"][0])

    def test_claimed_production_authorization_refused(self):
        self.contract["production_authorized"]=True
        self.write()
        self.assertIn("UNSUPPORTED_PRODUCTION_AUTHORIZATION",self.check()["errors"][0])

    def test_illegal_nested_filename_refused(self):
        self.contract["packages"][0]["file"]="../outside.zip"
        self.write()
        self.assertIn("INVALID_PACKAGE_LINE",self.check()["errors"][0])

    def test_same_run_post_build_manifest_allows_future_producer_without_prepinned_sha(self):
        self.contract["producer"]["run_id"]="same_run"
        self.contract["producer"]["artifact"]="PUBLIC-NEW-ARTIFACT"
        embedded=self.artifacts/"candidate-contract.json"
        embedded.write_text(json.dumps(self.contract))
        report=inspect(embedded,self.artifacts,"123456","PUBLIC-NEW-ARTIFACT","123456")
        self.assertEqual(report["status"],"QA_EXACT_BYTES_PASS_FIELD_AND_SOURCE_APPROVAL_BLOCKED",report)
        self.assertTrue(report["factory_validated_exact_bytes"])
        self.assertTrue(report["built_inside_factory"])
        self.assertFalse(report["source_approved"])
        self.assertFalse(report["production_authorized"])

    def test_same_run_manifest_from_other_run_fails_closed(self):
        self.contract["producer"]["run_id"]="same_run"
        embedded=self.artifacts/"candidate-contract.json"
        embedded.write_text(json.dumps(self.contract))
        report=inspect(embedded,self.artifacts,"123456","PUBLIC-NEW-ARTIFACT","78910")
        self.assertIn("PRODUCER_RUN_ID_NOT_PINNED_BY_CONTRACT",report["errors"][0])
        self.assertFalse(report["factory_validated_exact_bytes"])

    def test_embedded_fake_filename_cannot_bypass_extra_file_check(self):
        self.contract["producer"]["run_id"]="same_run"
        embedded=self.artifacts/"unregistered-contract.json"
        embedded.write_text(json.dumps(self.contract))
        report=inspect(embedded,self.artifacts,"123456","PUBLIC-NEW-ARTIFACT","123456")
        self.assertIn("UNTRUSTED_EMBEDDED_CONTRACT",report["errors"][0])

    def test_same_run_can_carry_sha_pinned_qa_evidence_manifest(self):
        self.contract["producer"]["run_id"]="same_run"
        evidence=self.artifacts/"qa-evidence.json"
        evidence.write_text('{"status":"QA_ONLY"}')
        self.contract["supporting_files"]=[{
            "file":evidence.name,"sha256":sha(evidence.read_bytes())
        }]
        embedded=self.artifacts/"candidate-contract.json"
        embedded.write_text(json.dumps(self.contract))
        result=inspect(embedded,self.artifacts,"123456","PUBLIC-NEW-ARTIFACT","123456")
        self.assertTrue(result["factory_validated_exact_bytes"],result)
        self.assertEqual(result["supporting_file_sha256"],[sha(evidence.read_bytes())])

    def test_modified_supporting_manifest_blocks_gate(self):
        evidence=self.artifacts/"qa-evidence.json"
        evidence.write_text('{"status":"QA_ONLY"}')
        self.contract["supporting_files"]=[{"file":evidence.name,"sha256":"0"*64}]
        self.write()
        self.assertIn("SUPPORTING_FILE_SHA_MISMATCH",self.check()["errors"][0])

    def test_undeclared_evidence_manifest_does_not_sneak_into_zip_artifact(self):
        (self.artifacts/"other-evidence.json").write_text('{"status":"FORGED_PASS"}')
        self.assertIn("ARTIFACT_CONTAINS_MISSING_OR_UNDECLARED_FILES",self.check()["errors"][0])

    def test_executable_cannot_be_rebranded_as_supporting_file(self):
        evidence=self.artifacts/"installer.exe"
        evidence.write_bytes(b"MZ")
        self.contract["supporting_files"]=[{"file":evidence.name,"sha256":sha(evidence.read_bytes())}]
        self.write()
        self.assertIn("SUPPORTING_FILES_MUST_BE_SHA_PINNED_SMALL_TEXT_ONLY",self.check()["errors"][0])

    def test_legacy_requires_actual_pinned_zip_and_cannot_fake_green(self):
        historic=pathlib.Path(__file__).resolve().parents[1]/"external-public-r268-provenance.json"
        r=inspect(historic,self.artifacts,"44025587468",
                  "R267-EMERGENCY-SCHEMA-QA-NO-HOST-DEPLOY","9999999")
        self.assertFalse(r["factory_validated_exact_bytes"])
        self.assertFalse(r["production_authorized"])


class WorkspaceCandidateIntakeTest(unittest.TestCase):
    """Synthetic unit fixtures, never evidence of a real Actions run or host install."""
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.temp.name)
        self.artifacts = self.root / "artifact"
        self.artifacts.mkdir()
        self.path = self.root / "candidate-contract.json"
        self.version = "3.0.0-g6.2-workspace.231zz-synthetic-qa"
        self.origin = dict(release_id="synthetic-old", version="synthetic-old", managed_tree_sha256="a"*64,
                           schema_fingerprint="migration-ledger-sha256-v1:"+"b"*64,
                           migration_head="0001_test", authority_epoch_policy="preserved", managed_files=3)
        names = ["VERSION.txt", "resources/local-managed-files-v1.json", "database/migrations/0001_test.sql"]
        files = {names[0]: (self.version+"\n").encode(), names[1]: enc({"files": names}),
                 names[2]: b"SELECT 1;"}
        web = zip_bytes(files)
        self.target = dict(self.origin, release_id="synthetic-new", version=self.version,
                           managed_tree_sha256=tree({k:(sha(v),len(v)) for k,v in files.items()}))
        self.requirements = dict(maintenance_supervisor_min="0.3.29", update_engine_min="0.3.29")
        self.manifest = dict(format="sokna-maintenance-release-set-v2.1", schema_version="2.1",
            release_type="local_only", release_set_id=self.target["release_id"],
            targets={"local":self.target}, supported_baselines=[{"local":self.origin}],
            artifacts={"local-web":dict(path="artifacts/local/web.zip",sha256=sha(web),size_bytes=len(web))},
            database={"local":{"rollback_after_boundary":"forbidden"}}, requirements=self.requirements,
            install_plan=[dict(phase="preflight",mutation=False)],
            pre_update_backup_policy=dict(required=True,on_failure="reject_pre_mutation",system_recovery_snapshot_required=True),
            for_install=False,production_pass=False,status="QA_ONLY_NOT_INSTALL",signature=None)
        self.package = self.artifacts / "local-synthetic.zip"
        self.web = web
        self.package.write_bytes(zip_bytes({"release-set.json":enc(self.manifest),"artifacts/local/web.zip":web}))
        self.build = dict(status="REGISTERED_SOURCE_LOCAL_UPDATE_QA_ONLY", production_authorized=False,
            operator_authorized=False,native_acceptance="NOT_RUN",exact_maintenance_pair_qualification="NOT_RUN",
            checkpoint="synthetic-cp",source_sha256="c"*64,update_file=self.package.name,
            update_sha256=sha(self.package.read_bytes()),version=self.version,target=self.target,
            web_sha256=sha(web),migrations=1,requirements=self.requirements,origins=[{"identity":self.origin}])
        self.index = dict(scope="QA_BUILD_EVIDENCE_ONLY_NOT_INSTALLABLE",head="d"*40,
            package_sha256=self.build["update_sha256"],source_sha256=self.build["source_sha256"],
            factory_used="NO_WORKSPACE_OFFICIAL_BUILDER_ONLY",factory_workflow_executed=False,
            production_authorized=False,files={})
        self.contract = dict(schema="sokna-candidate-contract-v1",component="local",production_authorized=False,
            producer=dict(kind="workspace",run_id=None,artifact=None,build_commit=self.index["head"],
                          library_file_id="libfile_"+"e"*32,build_receipt_sha256=""), transport=None,
            source_authority=dict(approved_checkpoint=self.build["checkpoint"],source_sha256=self.build["source_sha256"],
                                  source_approved_for_release=False),
            packages=[dict(file=self.package.name,sha256=self.build["update_sha256"],component="local",
                           kind="local-update",version=self.version)],supporting_files=[])
        self.pin_evidence()

    def tearDown(self):
        self.temp.cleanup()

    def pin_evidence(self):
        b = self.artifacts / "factory-build-receipt.json"
        e = self.artifacts / "evidence-index.json"
        b.write_bytes(enc(self.build))
        self.index["files"][b.name] = sha(b.read_bytes())
        e.write_bytes(enc(self.index))
        self.contract["producer"]["build_receipt_sha256"] = sha(b.read_bytes())
        self.contract["supporting_files"] = [dict(file=p.name,sha256=sha(p.read_bytes())) for p in (b,e)]

    def check(self, run="", artifact="", gate="", pin=True, artifact_id=None, embedded=False):
        p = self.artifacts / "candidate-contract.json" if embedded else self.path
        p.write_bytes(enc(self.contract))
        return inspect(p,self.artifacts,run,artifact,gate,
                       workspace_contract_sha256=sha(p.read_bytes()) if pin is True else pin,
                       transport_artifact_id=artifact_id)

    def rejected(self, result, code):
        self.assertIn(code,result["errors"][0],result)
        self.assertFalse(result["factory_validated_exact_bytes"])
        self.assertFalse(result.get("workspace_gate_validated_exact_bytes",False))
        self.assertFalse(result["production_authorized"])

    def test_workspace_original_no_actions_claim(self):
        r=self.check()
        self.assertTrue(r["workspace_gate_validated_exact_bytes"],r)
        self.assertFalse(r["factory_gate_used"])
        self.assertFalse(r["factory_validated_exact_bytes"])
        self.assertFalse(r["built_inside_factory"])
        self.assertIsNone(r["producer_run_id"])
        self.assertIsNone(r["transport_run_id"])
        self.assertTrue(r["workspace_builder_evidence_matches"])
        self.assertFalse(r["production_authorized"])

    def test_workspace_external_pin_and_no_embedded_contract(self):
        for pin in (None,"0"*64):
            self.rejected(self.check(pin=pin),"WORKSPACE_CONTRACT_SHA_REQUIRED_OR_MISMATCH")
        self.rejected(self.check(embedded=True),"WORKSPACE_CONTRACT_MUST_BE_EXTERNAL_PINNED_FILE")

    def test_workspace_reject_fake_producer_or_unregistered_transport(self):
        self.rejected(self.check(run="101",artifact="FIXTURE",gate="102"),"WORKSPACE_NO_ACTIONS_IDS_WITHOUT_TRANSPORT")
        self.contract["producer"]["run_id"]=101
        self.rejected(self.check(),"WORKSPACE_PRODUCER_IDENTITY")

    def test_workspace_transport_is_separate_and_requires_verified_artifact_id(self):
        self.contract["transport"]=dict(run_id=101,artifact="FIXTURE",artifact_id=103)
        self.rejected(self.check(run="101",artifact="FIXTURE",gate="102"),"WORKSPACE_TRANSPORT_IDENTITY_MISMATCH")
        self.rejected(self.check(run="101",artifact="FIXTURE",gate="102",artifact_id=104),"WORKSPACE_TRANSPORT_IDENTITY_MISMATCH")
        r=self.check(run="101",artifact="FIXTURE",gate="102",artifact_id=103)
        self.assertTrue(r["factory_validated_exact_bytes"],r)
        self.assertFalse(r["built_inside_factory"])
        self.assertIsNone(r["producer_run_id"])
        self.assertEqual(r["transport_run_id"],"101")
        self.assertEqual(r["transport_artifact_id"],103)
        self.assertFalse(r["production_authorized"])

    def test_workspace_reject_source_claim_and_wrong_builder(self):
        self.contract["source_authority"]["source_approved_for_release"]=True
        self.rejected(self.check(),"WORKSPACE_SOURCE_APPROVAL_MUST_REMAIN_UNPROVEN")
        self.contract["source_authority"]["source_approved_for_release"]=False
        self.build["source_sha256"]="f"*64
        self.pin_evidence()
        self.rejected(self.check(),"WORKSPACE_BUILDER_RECEIPT_MISMATCH")

    def test_workspace_reject_evidence_index_and_tampered_sidecar(self):
        self.index["head"]="f"*40
        self.pin_evidence()
        self.rejected(self.check(),"WORKSPACE_EVIDENCE_INDEX_MISMATCH")
        (self.artifacts/"factory-build-receipt.json").write_text("{}")
        self.rejected(self.check(),"SUPPORTING_FILE_SHA_MISMATCH")

    def test_workspace_reject_nonquarantine_outer_even_with_rebound_pins(self):
        self.manifest["status"]="OTHER"
        self.package.write_bytes(zip_bytes({"release-set.json":enc(self.manifest),"artifacts/local/web.zip":self.web}))
        digest=sha(self.package.read_bytes())
        self.build["update_sha256"]=self.index["package_sha256"]=self.contract["packages"][0]["sha256"]=digest
        self.pin_evidence()
        self.rejected(self.check(),"WORKSPACE_QUARANTINE_REQUIRED")

    def test_workspace_does_not_count_as_official_native_input_receipt(self):
        r=self.check()
        self.assertTrue(r["workspace_gate_validated_exact_bytes"],r)
        raw=enc(r)
        with self.assertRaisesRegex(ValueError,"UPDATE_INPUT_RECEIPT_SCOPE"):
            review_update_input(self.package,sha(self.package.read_bytes()),"local-update",raw,sha(raw))


if __name__=="__main__":
    unittest.main(verbosity=2)
