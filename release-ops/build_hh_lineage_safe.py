#!/usr/bin/env python3
"""Exact 231HB -> 231HH n07 historical-lineage repair. QA ONLY, NOT INSTALL AUTHORITY."""
import hashlib, io, json, pathlib, sys, zipfile

H=lambda b:hashlib.sha256(b).hexdigest()
HB_SHA="25bfd1ba2bb00bdbf0ebbdb3f6c9690ef8d2e368c1f778be779bb5f7c6a854cf"
HH_SHA="ec98503ea9fe4f1fe439ee0cbc34973d54e611e8595217f248abe4f4d36c666c"
BASE_TREE="55a51530640f8805910efa22738dfaa8c8d16abc7ca8606c302e339878ec01a0"
BASE_SCHEMA="d326a7a833e62b0854bc17daa94b8d93e8fa3d660de0ec0308415958dd7cde48"
VERS="3.0.0-g6.2-workspace.231hh-n07-hb-history-safe-20261211"
RELEASE="sokna-local-231hh-n07-hb-history-safe-qa-20261211"
REPAIR={"database/migrations/0079_cafe_staff_initial_accounts.sql",
        "database/migrations/0081_mohammad_buyer_inventory_expenses.sql"}

def unpack(blob):
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        names=z.namelist()
        assert z.testzip() is None and len(set(names))==len(names), "BAD_ZIP"
        assert all(not n.startswith("/") and "\\" not in n and ".." not in n.split("/") for n in names), "UNSAFE_PATH"
        return {n:z.read(n) for n in names}
def write(rows):
    buff=io.BytesIO()
    with zipfile.ZipFile(buff,"w") as z:
        for path,value in sorted(rows.items()):
            item=zipfile.ZipInfo(path,(2026,12,11,0,0,0))
            item.compress_type=zipfile.ZIP_DEFLATED
            item.create_system=3; item.external_attr=0o100644<<16
            z.writestr(item,value)
    return buff.getvalue()
def digest(rows, migration=False):
    names=sorted(n for n in rows if n.startswith("database/migrations/") and n.endswith(".sql")) if migration else sorted(rows)
    return H("".join(((n.rsplit("/",1)[-1][:-4] if migration else n)+"\0"+H(rows[n])+"\n") for n in names).encode())
def nested(path,name):
    blob=pathlib.Path(path).read_bytes()
    contents=unpack(blob)
    return contents.get(name,blob)
def run(hbpath,hhpath,outpath,receiptpath):
    hbbytes=nested(hbpath,"LOCAL-231HB-CONTROLLED-CANDIDATE-QA-ONLY.zip")
    hhbytes=nested(hhpath,"LOCAL-231HH-UNIVERSAL-UPDATE.zip")
    assert H(hbbytes)==HB_SHA and H(hhbytes)==HH_SHA, "ORIGINAL_ARCHIVE_SHA_MISMATCH"
    old=unpack(hbbytes); candidate=unpack(hhbytes)
    assert set(old)==set(candidate)=={"release-set.json","artifacts/local/web.zip"}, "RELEASE_STRUCTURE_DRIFT"
    hbm=json.loads(old["release-set.json"]); meta=json.loads(candidate["release-set.json"])
    hb=unpack(old["artifacts/local/web.zip"]); hh=unpack(candidate["artifacts/local/web.zip"])
    assert len(hb)==628 and len(hh)==629 and digest(hb)==BASE_TREE, "HB_SOURCE_DRIFT"
    assert digest(hb,True)==BASE_SCHEMA, "HB_SCHEMA_DRIFT"
    assert meta["supported_baselines"]==[{"local":hbm["targets"]["local"]}], "BASELINE_IDENTITY_DRIFT"
    assert meta["requirements"]=={"maintenance_supervisor_min":"0.3.31","update_engine_min":"0.3.31"}, "MAINTENANCE_MINIMUM_DRIFT"
    old_sql={n:H(v) for n,v in hb.items() if n.startswith("database/migrations/") and n.endswith(".sql")}
    new_sql={n:H(v) for n,v in hh.items() if n.startswith("database/migrations/") and n.endswith(".sql")}
    assert set(old_sql)==set(new_sql) and {n for n in old_sql if old_sql[n]!=new_sql[n]}==REPAIR, "UNQUALIFIED_HISTORICAL_SQL_CHANGE"
    for name in REPAIR:
        assert hh[name].startswith(b"-- Historical account seed retired by owner"), "UNEXPECTED_RETIRED_SOURCE"
        hh[name]=hb[name]  # Keep exact 231HB already-applied migration bytes; never replay on current HB.
    assert digest(hh,True)==BASE_SCHEMA, "HISTORICAL_SCHEMA_DRIFT"
    assert hh["VERSION.txt"].decode().strip()==meta["targets"]["local"]["version"],"PRODUCT_VERSION_DRIFT"
    hh["VERSION.txt"]=(VERS+"\n").encode()
    newweb=write(hh)
    meta["release_set_id"]=RELEASE;meta["targets"]["local"]["release_id"]=RELEASE
    meta["targets"]["local"]["version"]=VERS
    meta["targets"]["local"]["managed_tree_sha256"]=digest(hh)
    meta["targets"]["local"]["schema_fingerprint"]="migration-ledger-sha256-v1:"+BASE_SCHEMA
    meta["artifacts"]["local-web"]["sha256"]=H(newweb)
    meta["artifacts"]["local-web"]["size_bytes"]=len(newweb)
    meta["status"]="QA_HISTORY_COMPATIBILITY_REPAIRED_NOT_RELEASED"
    q=meta["qa_notes"]
    q["operator_install_allowed"]=False
    q["distribution_authorized"]=False
    q["production_deployment_authorized"]=False
    q["field_install_verified"]=False
    q["current_web_sha256"]=H(newweb)
    q.pop("source_sha256",None)
    q["source_approval_pending"]=True
    q["source_origin_sha256"]="c50d52cda6d0cf3ab5c988d776771a30f0d1f6a3d4c3357b542bee1ba6096084"
    q["distribution_scope"]="QA_ONLY_NOT_FOR_OPERATOR_RELEASE"
    q["qualification_scope"]="Historic SQL preserved; native Windows and real MariaDB restore requalification pending"
    qual=meta["qualification"]
    qual["real_mariadb"]=False;qual["business_backup_consistency_real_mariadb"]=False;qual["real_windows"]=False
    out=write({"release-set.json":(json.dumps(meta,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n").encode(),
               "artifacts/local/web.zip":newweb})
    pathlib.Path(outpath).write_bytes(out)
    report={"status":"QA_ONLY_NOT_INSTALL","zip_sha256":H(out),"web_sha256":H(newweb),
            "target_tree_sha256":digest(hh),"migration_schema_sha256":digest(hh,True),
            "unchanged_historical_migrations":len(old_sql),"new_migrations":0,
            "maintenance_min":"0.3.31","maintenance_max":None,
            "source_approved":False,"windows_native_approved":False,"real_db_restore_approved":False,
            "operator_release":False}
    pathlib.Path(receiptpath).write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=="__main__":
    if len(sys.argv)!=5:raise SystemExit("Usage: script HB_ARCHIVE HH_ARCHIVE OUT_ZIP OUT_JSON")
    run(*sys.argv[1:])
