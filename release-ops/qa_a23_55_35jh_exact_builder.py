#!/usr/bin/env python3
"""A23-55 controlled transition rehearsal. PRIVATE in-memory bytes; receipt only.
This is NOT a release authorizer. Public non-authorized QA inputs only; no Local package is written or uploaded.
Run only in the isolated GitHub Actions QA workflow with original pinned inputs.
"""
import hashlib, io, json, os, pathlib, stat, sys, zipfile

P = pathlib.Path
H = lambda b: hashlib.sha256(b).hexdigest()
J = lambda x: (json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()
TREE = lambda d: H("".join(n+"\0"+H(v)+"\n" for n,v in sorted(d.items())).encode())
CANON = lambda d,ex: H("".join(n+"\0"+str(len(v))+"\0"+H(v)+"\n" for n,v in sorted(d.items()) if n not in ex).encode())
SOURCE = "d516163f3092f8f2cca25befbf8a4e83f55eebc0def862a05311ada0bf92f5b5"
LOCAL_SOURCE = "dc256b982d969970b05eda5706f6a14c915332129afc01c49d71699b827f779f"
CORE = "f38c20083068e540d593876a2c527c51e0157f92"
LOCAL_C = "LOCAL-231GQ-CLEAN-WEB-QA-NOT-INSTALL.zip"
LOCAL_U = "LOCAL-231GQ-UPDATE-QA-NOT-INSTALL.zip"
PUBLIC_C = "PUBLIC-35JG-CLEAN-QA-NOT-INSTALL.zip"
PUBLIC_U = "PUBLIC-35JG-UPDATE-QA-NOT-INSTALL.zip"
PINS = {
    LOCAL_C:"6568e1d672283c177e90da3f6a4e8bd7dd55c3caeeea2117320feb45d0c18742",
    LOCAL_U:"0841e47cb33be3d9a6b25d3127b38af8dea15476287032148e7eeb4acf094bd2",
    PUBLIC_C:"913ead142eab481061cff7f12c7544612ed86d0c5986ff98068a38d676c77970",
    PUBLIC_U:"6e5be3523f65f1071fc52be730589e1b2620145016b03f3426ce085a552d1097",
    "SOKNA-A23-55-CUMULATIVE-SOURCE-QA-ONLY.zip":SOURCE,
    "LOCAL-A21-UPDATE-CANDIDATE-QA-ONLY.zip":"a0763360131c6e948bd3bff2acdac41afa657a8a1eef336b3ed9de9537092202",
}
TIER = "CONTROLLED_OPERATOR_FIELD_ACCEPTANCE_PENDING"
PUBLIC_VERSION = "3.0.0-g3.6-workspace.35jh-controlled-operator-20261201"
PUBLIC_RID = "sokna-public-35jh-controlled-operator-20261201"
META = {"VERSION.txt","resources/build-provenance.json","resources/release-identity-v1.json","src/Update/emergency-owner-v1.json"}

def read(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        ns = z.namelist()
        assert len(ns)==len(set(ns)) and z.testzip() is None
        assert all(n and not P(n).is_absolute() and ".." not in P(n).parts and "\\" not in n and ":" not in n and not n.endswith("/") for n in ns)
        assert all(not stat.S_ISLNK(i.external_attr>>16) for i in z.infolist())
        return {n:z.read(n) for n in ns}

def pin(raw,name):
    assert H(raw)==PINS[name], ("PIN_MISMATCH",name)
    return read(raw)

def load(root,name):
    raw=(root/name).read_bytes()
    return raw,pin(raw,name)

def pack(d,date=(2026,12,1,0,0,0)):
    b=io.BytesIO()
    with zipfile.ZipFile(b,"w") as z:
        for n,v in sorted(d.items()):
            i=zipfile.ZipInfo(n,date);i.create_system=3;i.external_attr=0o100644<<16;i.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(i,v,compresslevel=9)
    raw=b.getvalue()
    assert read(raw)==d
    return raw

def sql(d):
    return {n:H(v) for n,v in d.items() if n.startswith("database/migrations/") and n.endswith(".sql")}

def projection(src,component,clean,meta):
    expected={n[len("source/"+component+"/"):]:v for n,v in src.items() if n.startswith("source/"+component+"/")}
    assert set(expected)==set(clean)
    assert {n for n in clean if expected[n]!=clean[n]}<=meta
    return TREE(expected)

def main(root,out,public_qa_dir):
    assert __debug__ and os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("SOKNA_QA_DISPOSABLE")=="YES"
    _,src=load(root/"source","SOKNA-A23-55-CUMULATIVE-SOURCE-QA-ONLY.zip")
    sm=json.loads(src["candidate-manifest.json"])
    assert sm["production_authorized"] is False and len(sm["changed_or_added_relative_to_a21"])==37
    for p,row in sm["changed_or_added_relative_to_a21"].items(): assert H(src["source/"+p])==row["after"],p
    lc,l=load(root/"local",LOCAL_C);lu,louter=load(root/"local",LOCAL_U)
    pc,p=load(root/"public",PUBLIC_C);pu,pouter=load(root/"public",PUBLIC_U)
    a,oldouter=load(root/"historical","LOCAL-A21-UPDATE-CANDIDATE-QA-ONLY.zip")
    historical=json.loads((root/"historical-proof/A21-DELIVERY-RECEIPT.json").read_text(encoding="utf-8-sig"))
    assert historical["status"]=="PASS_EXACT_PACKAGES_CONTROLLED_OPERATOR_GATE"
    assert historical["local"]["sha256"]==H(a) and historical["local"]["core_ref"]==CORE
    assert len(l)==627 and len(p)==259 and len(sql(l))==93 and len(sql(p))==13
    lt=projection(src,"local",l,(META-{"src/Update/emergency-owner-v1.json"})|{"resources/local-managed-files-v1.json"})
    pt=projection(src,"public",p,META)
    assert lt=="6ec5f5d1bdf360a641e2987776ecf37b72e6512dc54de4636cb3ae87a7ceded9"
    for comp,raws in (("local",(LOCAL_C,LOCAL_U)),("public",(PUBLIC_C,PUBLIC_U))):
        contract=json.loads((root/comp/"candidate-contract.json").read_text())
        assert contract["production_authorized"] is False and contract["delivery_authorized"] is False
        assert {x["file"]:x["sha256"] for x in contract["packages"]}=={n:PINS[n] for n in raws}
        assert contract["source_authority"]["source_sha256"]==(LOCAL_SOURCE if comp=="local" else SOURCE)
    # Local: same exact web/target identity as the native 0.3.27 rehearsal.
    # This derives the same private positive native input, NOT an operator package.
    m=json.loads(louter["release-set.json"]);old=json.loads(oldouter["release-set.json"])
    assert set(louter)=={"release-set.json","artifacts/local/web.zip"} and louter["artifacts/local/web.zip"]==lc
    assert m["for_install"] is False and m["production_pass"] is False and m["signature"] is None
    assert m["qa_notes"]["maintenance_core_ref"]==old["qa_notes"]["maintenance_core_ref"]==CORE
    assert old["for_install"] is True and old["production_pass"] is True
    assert old["qa_notes"]["qualification_scope"].startswith("Historical identical Maintenance Core qualification only")
    assert old["qualification"]["failure_matrix_cases_required"]==308
    assert sql(read(oldouter["artifacts/local/web.zip"]))==sql(l)
    assert all(m[k]==old[k] for k in ["requirements","pre_update_backup_policy","database","recovery","install_plan"])
    assert m["requirements"]=={"maintenance_supervisor_min":"0.3.22","update_engine_min":"0.3.22"}
    assert m["supported_baselines"][:2]==old["supported_baselines"] and len(m["supported_baselines"])==3 and m["supported_baselines"][2]["local"]==old["targets"]["local"]
    assert m["targets"]["local"]["managed_tree_sha256"]==TREE(l) and m["artifacts"]["local-web"]["sha256"]==H(lc)
    m.update(status="CONTROLLED_CAFE_OPERATOR_FIELD_ACCEPTANCE_PENDING",for_install=True,production_pass=True,qualification=old["qualification"])
    m["qa_notes"]={"scope":"CONTROLLED_CAFE_OPERATOR_ONLY_FIELD_ACCEPTANCE_PENDING","cafe_production_approved":False,"field_install_verified":False,"operator_install_allowed":False,"qualification_scope":"Historical identical Maintenance Core only; disposable exact positive native qualification, no delivery authorized","maintenance_core_ref":CORE,"source_sha256":LOCAL_SOURCE,"historical_qualification_run":46122947853,"candidate_gate":"PRIVATE_DISPOSABLE_EXACT_NATIVE_TEST_ONLY"}
    local_private=pack({"artifacts/local/web.zip":lc,"release-set.json":J(m)},(2026,11,28,0,0,0))
    assert read(local_private)["artifacts/local/web.zip"]==lc
    native=json.loads((root/"native/delivery/a2352-native-receipt.json").read_text(encoding="utf-8-sig"))
    assert native["status"]=="PENDING_EXACT_FINAL_GATE" and native["delivery_authorized"] is False and native["private_disposable_input"] is True
    assert native["source_frozen_sha256"]==H(lu) and native["local"]["web_sha256"]==H(lc) and native["local"]["target"]==m["targets"]["local"]
    matrix=json.loads((root/"native/matrix-receipt.json").read_text(encoding="utf-8-sig"))
    assert matrix["status"]=="PASS" and matrix["candidate_sha256"]==native["local"]["sha256"] and matrix["origin"]=="GK"
    assert matrix["phase"]=="COMMITTED" and matrix["independent_restore"] is True and matrix["actual_field_host"] is False
    # Public: use prior controlled-stamping technique; never transfer authorization.
    q=json.loads(pouter["manifest.json"])
    assert q["provenance"]["installation_authorized"] is False and q["provenance"]["production_host_qualified"] is False
    managed0={n[8:]:v for n,v in pouter.items() if n.startswith("payload/")}
    protected=set(p)-set(managed0)
    assert set(pouter)=={"manifest.json"}|{"payload/"+n for n in managed0}
    assert len(protected)==6 and len(managed0)==253 and all(p[n]==v for n,v in managed0.items())
    assert q["target_managed_tree_sha256"]==TREE(managed0)
    d=dict(p);d["VERSION.txt"]=(PUBLIC_VERSION+"\n").encode()
    k="src/Update/emergency-owner-v1.json";o=json.loads(p[k]);assert o["release_version"]==q["version"] and o["sha256"]==H(p["src/Update/EmergencyOwnerCandidate.php"]);o["release_version"]=PUBLIC_VERSION;d[k]=J(o)
    k="resources/release-identity-v1.json";i=json.loads(p[k]);ex=set(i["source"]["digest_excludes"])|protected
    assert CANON(p,ex)==i["source"]["canonical_tree_sha256"]
    i.update(version=PUBLIC_VERSION,release_set_id=PUBLIC_RID,qualification={"tier":TIER,"claim_rule":"Controlled explicit operator only after separately verified exact final delivery receipt; exact baseline and independent owner transition required. Field and production acceptance pending."})
    i["source"]["canonical_tree_sha256"]=CANON(d,ex);d[k]=J(i)
    k="resources/build-provenance.json";v=json.loads(p[k]);v.update(version=PUBLIC_VERSION,release_set_id=PUBLIC_RID,classification=TIER,scope="A23-55 exact functional tree; private controlled metadata rehearsal pending final gate",operator_warning="DO NOT INSTALL OR DISTRIBUTE; private rehearsal only; exact final delivery receipt required",full_business_acceptance=False,installed_host_accepted=False,production_host_install_verified=False,db_migration_mariadb_qualification="EXACT_FINAL_ARCHIVE_PENDING");d[k]=J(v)
    assert {n for n in d if d[n]!=p[n]}==META and sql(d)==sql(p) and CANON(d,ex)==i["source"]["canonical_tree_sha256"]
    assert all(d[n]==p[n] for n in protected)
    managed={n:v for n,v in d.items() if n not in protected}
    q.update(version=PUBLIC_VERSION,target_managed_tree_sha256=TREE(managed),files=[{"path":n,"sha256":H(v),"size":len(v)} for n,v in sorted(managed.items())])
    q["provenance"].update(build="A23-55 controlled transition rehearsal",release_qualification=TIER,qualification_qa_run="EXACT_FINAL_DELIVERY_RECEIPT_REQUIRED",installation_authorized=False,production_host_qualified=False,offline_qualified=False,host_operator_note="PRIVATE REHEARSAL; no distribution or installation. Exact final gate and independent owner required.")
    pclean=pack(d);pupdate=pack({"manifest.json":J(q)}|{"payload/"+n:v for n,v in managed.items()})
    assert all("payload/"+n not in read(pupdate) for n in protected)
    # Test the pin guard independently of the happy path. Never write the private bytes.
    try: pin(lu+b"tamper",LOCAL_U)
    except AssertionError: pass
    else: raise AssertionError("TAMPER_ACCEPTED")
    receipt={"status":"PASS_PRIVATE_CONTROLLED_TRANSITION_REHEARSAL","source_sha256":SOURCE,"source_approval_status":"WORKSPACE_AND_REG003_NOT_VERIFIED","owner_direction":"PREPARE_ONLY","source_approved":False,"operator_package_created":False,"controlled_operator_delivery_authorized":False,"production_authorized":False,"automatic_deployment_authorized":False,"private_installable_bytes_written":False,
        "local":{"version":m["targets"]["local"]["version"],"web_sha256":H(lc),"raw_source_tree":lt,"private_outer_sha256":H(local_private),"prior_private_outer_sha256":native["local"]["sha256"],"prior_private_outer_exact_match":H(local_private)==native["local"]["sha256"],"functional_files_changed":0,"windows_changed":False,"minimum_maintenance":m["requirements"],"baselines":m["supported_baselines"],"final_delivery_receipt_required":True},
        "public":{"provisional_version":PUBLIC_VERSION,"version_registry_reserved":False,"raw_source_tree":pt,"clean_preview_sha256":H(pclean),"update_preview_sha256":H(pupdate),"managed_tree":TREE(managed),"changed_paths":sorted(META),"functional_files_changed":0,"migrations":13,"protected_pins":{n:H(d[n]) for n in sorted(protected)},"baselines":q["compatibility"]["supported_baselines"],"final_exact_native_http_owner_gate_required":True},
        "negative_tamper_test":"PASS","remaining":["authoritative Workspace and REG-003/HOLD approval","final package/receipt identity and version reservation","Local final controlled outer exact qualification","Public final exact Routine/Emergency, Clean and Owner readback","real host Preflight, backup/restore and field acceptance"]}
    assert receipt["local"]["prior_private_outer_exact_match"] is True
    assert H(pclean)=="01aec18acd9a54f1ea997efc28a94a2b78807ebe851c6958e4a6234e52002aa9"
    assert H(pupdate)=="b468f497a312a54aaaa04b829403c9d9365fdbe30ab25cc13a050e963f8a214b"
    assert TREE(managed)=="3c5cf8058967aec77c7ff190c0367d620787dad35f7e196566e519ec478c7245"
    assert q["provenance"]["installation_authorized"] is False
    public_qa_dir.mkdir(parents=True,exist_ok=False)
    (public_qa_dir/"PUBLIC-35JH-CLEAN-QA-NOT-INSTALL.zip").write_bytes(pclean)
    (public_qa_dir/"PUBLIC-35JH-UPDATE-QA-NOT-INSTALL.zip").write_bytes(pupdate)
    (public_qa_dir/"candidate-contract.json").write_bytes(J({"production_authorized":False,"delivery_authorized":False}))
    (public_qa_dir/"preview-receipt.json").write_bytes(J({"status":"EXACT_PRIVATE_PUBLIC_QA_BYTES_ONLY","production_authorized":False,"delivery_authorized":False,"packages":[{"file":"PUBLIC-35JH-CLEAN-QA-NOT-INSTALL.zip","sha256":H(pclean)},{"file":"PUBLIC-35JH-UPDATE-QA-NOT-INSTALL.zip","sha256":H(pupdate)}],"protected_owner_pins":receipt["public"]["protected_pins"]}))
    receipt["private_installable_bytes_written"]=False
    receipt["public_non_authorized_qa_inputs_written"]=True
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_bytes(J(receipt))
    print(json.dumps(receipt,indent=2))
if __name__=="__main__":
    assert len(sys.argv)==4
    main(P(sys.argv[1]),P(sys.argv[2]),P(sys.argv[3]))
