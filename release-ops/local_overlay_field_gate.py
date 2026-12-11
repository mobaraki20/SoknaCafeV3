#!/usr/bin/env python3
"""Fail-closed, read-only field overlay triage; NEVER an installation permit.

Do not add private support bundle bytes to the repository. Feed this gate only
redacted evidence. It may never convert synthetic QA into field acceptance.
"""
import argparse
import hashlib
import json
import pathlib
import zipfile

TRUSTED_RECOVERY_SHA256 = "fd36bf0170a357aa3d0a283e9989fa0b442607f238bb70b659c2def8f5791598"
TRUSTED_RECOVERY_BYTES = 7303
TRUSTED_SOURCE_COMMIT = "d4bf92845de03dbf781510deb34d313fe7b09724"


def read_json(path):
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8-sig"))


def inspect(overlay, identity, operations, package_path, active_slot=None):
    checks, flags = [], []
    with zipfile.ZipFile(package_path) as z:
        package = json.loads(z.read("release-set.json"))
        payload = z.read(package["artifacts"]["local-web"]["path"])
        package_sha = hashlib.sha256(pathlib.Path(package_path).read_bytes()).hexdigest()
        nested_sha = hashlib.sha256(payload).hexdigest()
        if nested_sha != package["artifacts"]["local-web"]["sha256"]:
            flags.append("PACKAGE_NESTED_SHA_MISMATCH")
    checks.append("original_zip_nested_hash_checked")
    current = identity["identity"]["local"]
    baseline_keys = ("release_id", "version", "managed_tree_sha256",
                     "migration_head", "schema_fingerprint", "authority_epoch_policy")
    baselines = [row["local"] for row in package.get("supported_baselines", [])]
    if not any(all(current.get(k) == b.get(k) for k in baseline_keys) for b in baselines):
        flags.append("EXACT_SOURCE_BASELINE_MISMATCH")
    checks.append("installed_identity_compared_to_original_zip")
    for field, contract in (("maintenance_supervisor_version", "maintenance_supervisor_min"),
                            ("update_engine_version", "update_engine_min")):
        try:
            installed = tuple(map(int, identity["identity"][field].split(".")))
            minimum = tuple(map(int, package["requirements"][contract].split(".")))
            if installed < minimum:
                flags.append("MAINTENANCE_MINIMUM_NOT_MET")
        except (KeyError, AttributeError, ValueError, TypeError):
            flags.append("MAINTENANCE_VERSION_UNVERIFIED")
    checks.append("minimum_maintenance_contract_checked")
    last = operations["operations"][0]
    if not (last.get("operation_type") == "update.local-package-preflight"
            and last.get("state") == "rejected_pre_mutation"
            and last.get("result_message") == "STABLE_RECOVERY_EXISTING_OVERLAY_NOT_QUALIFIED"
            and last.get("activation_performed") is False
            and last.get("database_mutation_performed") is False):
        flags.append("FIELD_FAILURE_SCOPE_NOT_ATTESTED")
    checks.append("most_recent_failure_and_no_mutation_confirmed")
    roots = [r for r in overlay.get("installations", [])
             if r.get("install_root", "").upper() == "D:\\SOKNA"]
    files = roots[0].get("files", []) if len(roots) == 1 else []
    if len(files) != 2:
        flags.append("EXPECTED_WEB_AND_PERSISTENT_PAIR_NOT_ATTESTED")
    for f in files:
        if not (f.get("present") is True and f.get("sha256") == TRUSTED_RECOVERY_SHA256
                and f.get("size_bytes") == TRUSTED_RECOVERY_BYTES
                and f.get("reparse_point") is False):
            flags.append("FIELD_OVERLAY_UNQUALIFIED")
    checks.append("web_and_persistent_overlay_sha_checked")
    # The field collector reports Web and persistent copies, not the physical
    # active slot that StableLocalRecoveryOverlayRepair actually opens.
    if active_slot is None:
        flags.append("ACTIVE_SLOT_PHYSICAL_PATH_AND_HASH_NOT_COLLECTED")
    elif not (active_slot.get("same_target_as_web_junction") is True
              and active_slot.get("present") is True
              and active_slot.get("sha256") == TRUSTED_RECOVERY_SHA256
              and active_slot.get("size_bytes") == TRUSTED_RECOVERY_BYTES
              and active_slot.get("reparse_point") is False):
        flags.append("ACTIVE_SLOT_OVERLAY_NOT_ATTESTED")
    checks.append("active_slot_requires_independent_read_only_attestation")
    return {
        "format": "sokna-hh-field-overlay-factory-triage-v1",
        "scope": "read_only_field_evidence_no_host_mutation",
        "trusted_source_commit": TRUSTED_SOURCE_COMMIT,
        "trusted_overlay_sha256": TRUSTED_RECOVERY_SHA256,
        "package_sha256": package_sha,
        "package_web_sha256": nested_sha,
        "observed_maintenance_supervisor": identity["identity"].get("maintenance_supervisor_version"),
        "observed_update_engine": identity["identity"].get("update_engine_version"),
        "checks": checks, "blockers": sorted(set(flags)),
        "field_acceptance": False,
        "production_authorized": False,
        "installable_release_issued": False,
        "status": "BLOCKED_FIELD_EVIDENCE" if flags else "READONLY_FIELD_PROOFS_COMPLETE_NOT_INSTALL_ACCEPTANCE",
    }


def main():
    ap = argparse.ArgumentParser()
    for flag in ("overlay", "identity", "operations", "zip", "out"):
        ap.add_argument("--" + flag, required=True)
    ap.add_argument("--active-slot")
    a = ap.parse_args()
    result = inspect(read_json(a.overlay), read_json(a.identity),
                     read_json(a.operations), a.zip,
                     read_json(a.active_slot) if a.active_slot else None)
    pathlib.Path(a.out).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                                  encoding="utf-8")
    print(result["status"], ",".join(result["blockers"]))
    return 2 if result["blockers"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
