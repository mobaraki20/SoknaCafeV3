import importlib.util
import hashlib
import json
import pathlib
import tempfile
import unittest
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("field_gate", ROOT / "local_overlay_field_gate.py")
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


class FieldOverlayGateTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.package = pathlib.Path(temp.name) / "hh.zip"
        payload = b"controlled-fixture"
        baseline = {
            "release_id": "hb", "version": "HB", "managed_tree_sha256": "tree",
            "migration_head": "0094", "schema_fingerprint": "ledger",
            "authority_epoch_policy": "preserved"
        }
        manifest = {
            "artifacts": {"local-web": {
                "path": "artifacts/local/web.zip", "sha256": hashlib.sha256(payload).hexdigest()
            }},
            "requirements": {"maintenance_supervisor_min": "0.3.29",
                             "update_engine_min": "0.3.29"},
            "supported_baselines": [{"local": baseline}]
        }
        with zipfile.ZipFile(self.package, "w") as z:
            z.writestr("release-set.json", json.dumps(manifest))
            z.writestr("artifacts/local/web.zip", payload)
        self.identity = {"identity": {
            "local": baseline, "maintenance_supervisor_version": "0.3.30",
            "update_engine_version": "0.3.30"
        }}
        self.operations = {"operations": [{
            "operation_type": "update.local-package-preflight",
            "state": "rejected_pre_mutation",
            "result_message": "STABLE_RECOVERY_EXISTING_OVERLAY_NOT_QUALIFIED",
            "activation_performed": False, "database_mutation_performed": False
        }]}
        self.overlay = {"installations": [{"install_root": "D:\\SOKNA", "files": [
            {"present": True, "sha256": gate.TRUSTED_RECOVERY_SHA256,
             "size_bytes": gate.TRUSTED_RECOVERY_BYTES, "reparse_point": False},
            {"present": True, "sha256": gate.TRUSTED_RECOVERY_SHA256,
             "size_bytes": gate.TRUSTED_RECOVERY_BYTES, "reparse_point": False}
        ]}]}
        self.active = {
            "same_target_as_web_junction": True, "present": True,
            "sha256": gate.TRUSTED_RECOVERY_SHA256,
            "size_bytes": gate.TRUSTED_RECOVERY_BYTES, "reparse_point": False
        }

    def run_gate(self, active=None):
        return gate.inspect(self.overlay, self.identity, self.operations,
                            self.package, active)

    def test_actual_field_evidence_incomplete_without_physical_slot(self):
        result = self.run_gate()
        self.assertIn("ACTIVE_SLOT_PHYSICAL_PATH_AND_HASH_NOT_COLLECTED",
                      result["blockers"])
        self.assertFalse(result["field_acceptance"])

    def test_complete_read_only_proof_is_not_install_permission(self):
        result = self.run_gate(self.active)
        self.assertEqual(result["blockers"], [])
        self.assertEqual(result["status"],
                         "READONLY_FIELD_PROOFS_COMPLETE_NOT_INSTALL_ACCEPTANCE")
        self.assertFalse(result["production_authorized"])
        self.assertFalse(result["installable_release_issued"])

    def test_wrong_physical_slot_hash_still_blocks_even_if_web_sha_matches(self):
        self.active["sha256"] = "0" * 64
        result = self.run_gate(self.active)
        self.assertIn("ACTIVE_SLOT_OVERLAY_NOT_ATTESTED", result["blockers"])

    def test_source_baseline_mismatch_blocks(self):
        self.identity["identity"]["local"]["version"] = "HA"
        result = self.run_gate(self.active)
        self.assertIn("EXACT_SOURCE_BASELINE_MISMATCH", result["blockers"])

    def test_older_maintenance_engine_blocks(self):
        self.identity["identity"]["update_engine_version"] = "0.3.27"
        result = self.run_gate(self.active)
        self.assertIn("MAINTENANCE_MINIMUM_NOT_MET", result["blockers"])

    def test_untrusted_persistent_overlay_blocks(self):
        self.overlay["installations"][0]["files"][1]["sha256"] = "a" * 64
        result = self.run_gate(self.active)
        self.assertIn("FIELD_OVERLAY_UNQUALIFIED", result["blockers"])


if __name__ == "__main__":
    unittest.main()
