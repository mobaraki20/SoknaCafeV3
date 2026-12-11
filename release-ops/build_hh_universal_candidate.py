#!/usr/bin/env python3
"""Rebuild immutable HB→HH universal Local-only candidate from original Windows-accepted ZIP.

No Windows installation, schema, Local PHP or Maintenance binaries are modified.
This build is NOT permission to deploy to café or proof of a field installation.
Release may publish only if the same exact output passes Windows native panel,
shared factory gate, backup/restore and fail-closed checks.
"""
import argparse, hashlib, io, json, pathlib, zipfile

ORIGINAL_SHA = "5d9ef1784941f1b0cc1601e4d9a1c4f85896e2324347c0456f4e837049df5a37"
WEB_SHA = "22cccef53e3f73167a357da07dabfaefeb7d4574c2f81717009b25104290d47a"
HB_TREE_SHA = "55a51530640f8805910efa22738dfaa8c8d16abc7ca8606c302e339878ec01a0"
HH_TREE_SHA = "6e75b7bb2b6ba2a466221deef688a5a316a928daeb8c2685f29192e2997c0b19"
FINAL_SHA = "ec98503ea9fe4f1fe439ee0cbc34973d54e611e8595217f248abe4f4d36c666c"
FINAL_NAME = "LOCAL-231HH-UNIVERSAL-UPDATE.zip"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def build(source, output):
    data = source.read_bytes()
    if sha(data) != ORIGINAL_SHA:
        raise ValueError("INPUT_NOT_EXACT_ORIGINAL_WINDOWS_ACCEPTED_HH_ZIP")
    with zipfile.ZipFile(io.BytesIO(data)) as za:
        if za.testzip() is not None or set(za.namelist()) != {"release-set.json","artifacts/local/web.zip"}:
            raise ValueError("INVALID_HH_ORIGINAL_ARCHIVE")
        m = json.loads(za.read("release-set.json"))
        web = za.read("artifacts/local/web.zip")
    if sha(web) != WEB_SHA or m["artifacts"]["local-web"]["sha256"] != WEB_SHA:
        raise ValueError("WEB_PAYLOAD_DRIFT")
    if m["supported_baselines"][0]["local"]["managed_tree_sha256"] != HB_TREE_SHA or len(m["supported_baselines"]) != 1:
        raise ValueError("UNQUALIFIED_LOCAL_BASELINE")
    if m["targets"]["local"]["managed_tree_sha256"] != HH_TREE_SHA or m["release_type"] != "local_only":
        raise ValueError("LOCAL_TARGET_DRIFT")
    if m["requirements"]["maintenance_supervisor_min"] != "0.3.29" or m["requirements"]["update_engine_min"] != "0.3.29":
        raise ValueError("ORIGINAL_MINIMUM_CHANGED")
    if m["for_install"] is not True or m["production_pass"] is not True or m["signature"] is not None:
        raise ValueError("ORIGINAL_PANEL_CONTRACT_NOT_QUALIFIED")
    q=m["qa_notes"]
    if q["distribution_scope"] != "OWNER_HOME_TEST_COMPUTER_ONLY" or q["field_install_verified"] is not False or q["cafe_production_approved"] is not False:
        raise ValueError("ORIGINAL_FIELD_CLAIM_CHANGED")
    m["release_set_id"] = "sokna-local-231hh-hb-universal-controlled-20261211"
    m["targets"]["local"]["release_id"] = m["release_set_id"]
    m["sequence"] = 202612110001
    m["created_at"] = "2026-12-11T00:00:00Z"
    m["status"] = "CONTROLLED_HH_UNIVERSAL_FIELD_ACCEPTANCE_PENDING"
    m["requirements"]["maintenance_supervisor_min"] = "0.3.31"
    m["requirements"]["update_engine_min"] = "0.3.31"
    q["scope"] = "ANY_QUALIFIED_LOCAL_231HB_INSTALLATION"
    q["distribution_scope"] = "COMPATIBLE_231HB_INSTALLATIONS"
    q["distribution_authorized"] = True
    q["installation"] = "LOCAL HB TO HH ONLY; any host with exact verified HB source, Maintenance >=0.3.31 and verified backup. No Public or unrelated component updates."
    q["qualification_scope"] = "NATIVE HH QUALIFICATION REQUIRED BEFORE PUBLICATION: HH tested with pinned Maintenance 0.3.31; no field acceptance or cafe production authorization"
    q["universal_maintenance_minimum_rationale"] = "0.3.30 recovery resource is not the trusted LF payload; fixed resource available from 0.3.31. Future versions require healthy runtime contract."
    for k in ["owner_home_test_authorization","windows_lab_verified_hash","windows_lab_result_artifact_id","windows_lab_run_id","universal_candidate_not_yet_authorized"]:
        q.pop(k,None)
    output.parent.mkdir(parents=True,exist_ok=True)
    payload=(json.dumps(m,sort_keys=True,separators=(",",":"),ensure_ascii=False)+"\n").encode("utf8")
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w") as zout:
        for name,bytes_ in sorted({"release-set.json":payload,"artifacts/local/web.zip":web}.items()):
            info=zipfile.ZipInfo(name,(2026,12,4,0,0,0))
            info.compress_type=zipfile.ZIP_DEFLATED
            info.create_system=3
            info.external_attr=0o100644<<16
            zout.writestr(info,bytes_)
    result=buf.getvalue()
    if sha(result) != FINAL_SHA:
        raise ValueError("FINAL_OUTER_ARCHIVE_DETERMINISTIC_SHA_MISMATCH_"+sha(result))
    with zipfile.ZipFile(io.BytesIO(result)) as test:
        if test.testzip() is not None or test.read("artifacts/local/web.zip") != web:
            raise ValueError("OUTER_ZIP_SELFTEST_FAILED")
    output.write_bytes(result)
    print(json.dumps({"status":"BUILT_EXACT_UNIVERSAL_HH_CANDIDATE_NOT_FIELD_VERIFIED",
        "original_sha256":ORIGINAL_SHA,"universal_sha256":FINAL_SHA,"web_sha256":WEB_SHA,
        "origin_tree_sha256":HB_TREE_SHA,"target_tree_sha256":HH_TREE_SHA,
        "maintenance_min":"0.3.31","source_maintenance_version_pin":False,
        "cafe_production_approved":False,"field_install_verified":False},indent=2))


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--source",required=True,type=pathlib.Path)
    p.add_argument("--output",required=True,type=pathlib.Path)
    a=p.parse_args()
    build(a.source,a.output)
