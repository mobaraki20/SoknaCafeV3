#!/usr/bin/env python3
"""A23-55 exact candidate handoff evidence gate. QA decisions only, never installation."""
import hashlib,json,pathlib,sys
P=pathlib.Path
SOURCE="d516163f3092f8f2cca25befbf8a4e83f55eebc0def862a05311ada0bf92f5b5"
LU="d181f39b325994c9562a2afa2ee80e8501193b58215c02a8090e344f56afd08d"
LC="6568e1d672283c177e90da3f6a4e8bd7dd55c3caeeea2117320feb45d0c18742"
LQA="0841e47cb33be3d9a6b25d3127b38af8dea15476287032148e7eeb4acf094bd2"
LT="7ae6ded1084cb5070b84f12c2bad060f2329af4e73be3c5020c1c616810e40f9"
PU="b468f497a312a54aaaa04b829403c9d9365fdbe30ab25cc13a050e963f8a214b"
PC="01aec18acd9a54f1ea997efc28a94a2b78807ebe851c6958e4a6234e52002aa9"
PT="3c5cf8058967aec77c7ff190c0367d620787dad35f7e196566e519ec478c7245"
PV="3.0.0-g3.6-workspace.35jh-controlled-operator-20261201"
BASE_LOCAL={"R307":"5455c9d2ea4762a050d826f59c1896f7e22827b1cdad9f6106bca356ba94b186","GK":"b8019526c9fcbbe65bc5cf564769e62ca9175b956dfaee8cade6097f60309b52","GL":"12e65bc60680963c874c8a9b1322c0fc932bd2acad47d7f61cf1af5963f4bc6d"}
BASE_PUBLIC={"35ip":"0adebb8a0888017289f843be9c9e109bb6710fca114e31fde74da027edd1f584","35iy":"c71ab6c235f72afdb9762cc5460a63731770c17086dafa290a21398037fabbe6","35jb":"e4eca22d180b57ad700ea24361a20f439b5372a8ae15f2e077eb7f0e8026339e"}
def need(ok,msg):
    if not ok: raise ValueError(msg)
def flags(r,*keys):
    for k in keys: need(r.get(k) is False,"unsafe or missing flag "+k)
def yes(r,*keys):
    for k in keys: need(r.get(k) is True,"missing positive evidence "+k)
def load(root,artifact,file):
    d=root/artifact
    paths=list(d.rglob(file))
    need(len(paths)==1,"missing/duplicate receipt "+artifact+"/"+file)
    return json.loads(paths[0].read_text(encoding="utf-8-sig"))
def evaluate(root):
    build=load(root,"SOKNA-35JH-EXACT-BUILD-RECEIPT-ONLY","controlled-transition-receipt.json")
    need(build["status"]=="PASS_PRIVATE_CONTROLLED_TRANSITION_REHEARSAL" and build["source_sha256"]==SOURCE,"build source")
    flags(build,"source_approved","operator_package_created","controlled_operator_delivery_authorized","production_authorized","automatic_deployment_authorized")
    l=build["local"];p=build["public"]
    yes(l,"prior_private_outer_exact_match");flags(l,"windows_changed")
    need(l["private_outer_sha256"]==l["prior_private_outer_sha256"]==LU and l["web_sha256"]==LC,"Local byte identity")
    need(p["update_preview_sha256"]==PU and p["clean_preview_sha256"]==PC and p["managed_tree"]==PT and p["provisional_version"]==PV,"Public byte identity")
    pins=p["protected_pins"];need(len(pins)==6 and p["migrations"]==13,"protected scope")
    native=[]
    for origin,fault in [("R307","none"),("GK","none"),("GL","none"),("GK","APACHE_STOPPED"),("GK","POINTER_SWITCHED")]:
        artifact=f"SOKNA-A23-52-NATIVE-0327-{origin}-{fault}-RECEIPT"
        q=load(root,artifact,"matrix-receipt.json"); s=load(root,artifact,"a2352-0327-source-scope.json")
        need(q["status"]=="PASS" and q["candidate_sha256"]==LU and q["target_tree_sha256"]==LT and q["origin_tree_sha256"]==BASE_LOCAL[origin] and q["origin"]==origin and q["fault"]==fault and q["migrations"]==93,"native exact "+artifact)
        need(q["phase"]==("COMMITTED" if fault=="none" else "RECOVERED_TO_PREVIOUS_SLOT"),"native terminal "+artifact)
        yes(q,"independent_restore","package_admission_tested","disposable_only")
        if fault=="none": yes(q,"panel_activation_tested")
        flags(q,"distribution_authorized","actual_field_host")
        need(s["source_ref"]=="d4bf92845de03dbf781510deb34d313fe7b09724" and s["frozen_target_sha256"]==LQA,"maintenance source")
        yes(s,"exact_source_bytes");flags(s,"published_exe_binary_tested","actual_host","distribution_authorized")
        native.append({"origin":origin,"fault":fault,"phase":q["phase"]})
    clean=load(root,"SOKNA-A23-52-EXACT-WINDOWS-CLEAN-EVIDENCE","checkpoint78-standard-clean-web-receipt.json")
    need(clean["status"]=="PASS" and clean["package_sha256"]==LC and clean["db_migrations"]==93,"Local clean hash")
    yes(clean,"actual_http_setup","duplicate_rejected","standard_zip_clean_install","exact_candidate_runtime","actual_windows","disposable_only")
    flags(clean,"distribution_authorized","runtime_lock_qualified")
    minimum=[]
    for v in ("0.3.18","0.3.22","0.3.26","0.3.27"):
        q=load(root,f"SOKNA-A23-55-MAINTENANCE-MINIMUM-{v}-QA","minimum-receipt.json")
        need(q["status"]=="PASS_VERSION_ADMISSION_CONTRACT" and q["source_version"]==v and q["exact_package_sha256"]==LQA and q["minimum"]=="0.3.22","minimum exact "+v)
        flags(q,"actual_installed_binary","activation_tested","production_authorized","delivery_authorized")
        yes(q,"modeled_identity")
        cases=q["cases"]
        expected=["EXPECTED_REJECTION"] if v=="0.3.18" else ["PASS_VERIFY_ONLY","EXPECTED_REJECTION","EXPECTED_REJECTION"]
        need([x["status"] for x in cases]==expected,"minimum outcomes "+v)
        if v=="0.3.18":need("Supervisor" in cases[0]["reason"],"supervisor rejection")
        else:need("Update Engine" in cases[1]["reason"] and "exact supported baseline" in cases[2]["reason"],"minimum negative checks")
        minimum.append({"version":v,"outcome":expected[0]})
    routes=[]
    for origin,tree in BASE_PUBLIC.items():
        for route in ("routine","emergency"):
            q=load(root,f"SOKNA-35JH-HISTORICAL-PUBLIC-{origin}-{route}-EVIDENCE","route-receipt.json")
            need(q["status"]=="PASS_HISTORICAL_COLD_ROUTE" and q["origin"]==origin and q["route"]==route and q["source_tree"]==tree and q["target_tree"]==PT and q["target_version"]==PV and q["target_ledger"]==13 and q["package_sha256"]==PU,"historical route exact "+origin+" "+route)
            yes(q,"all_six_pins","old_rows_preserved","independent_restore","all_259_files","cold_owner_test_only")
            flags(q,"operator_owner_executor_qualified","actual_host","production_authorized")
            routes.append({"origin":origin,"route":route,"owner_executor":"cold QA only"})
    for route in ("routine","emergency"):
        a=f"SOKNA-35JH-OWNER-{route}-QA-EVIDENCE"
        q=load(root,a,"route-receipt.json"); t=load(root,a,"owner-readback-terminal.json")
        before=load(root,a,"owner-readback-before.json");applied=load(root,a,"owner-readback-applied.json")
        ex=load(root,a,"executor-first-receipt.json");replay=load(root,a,"executor-replay-receipt.json")
        host=load(root,a,"external-host-gate-receipt.json")
        need(q["status"]=="PASS" and q["source"]=="3.0.0-g3.6-workspace.35jc-a21-postrelease-20261128" and q["target"]==PV and q["route"]==route and q["package_sha256"]==PU and q["clean_sha256"]==PC and q["managed_tree"]==PT and q["migrations"]==13 and q["all_product_files"]==259 and q["protected_after"]==pins,"owner route "+route)
        yes(q,"backup_verified","data_preserved_before_takeover","installed_owner_smoke");flags(q,"production_authorized")
        for r,state in [(before,"PASS_PENDING_OWNER_REQUIRED"),(applied,"PASS_PENDING_OWNER_APPLIED"),(t,"PASS_TERMINAL_READBACK")]:
            need(r["status"]==state and r["version"]==PV and r["managed_tree_sha256"]==PT,"owner readback "+state)
            yes(r,"read_only");flags(r,"reopen_authorized","delivery_authorized","production_authorized")
        yes(applied,"all_six_target_pins");yes(t,"all_six_target_pins")
        need(t["protected_pins"]==pins and t["ledger_count"]==13 and t["pending_migrations"]==[],"terminal owner pins")
        for r in (ex,replay):
            need(r["status"]=="PASS_OWNER_APPLY_PENDING_COMMIT" and r["version"]==PV and r["managed_tree_sha256"]==PT,"executor exact")
            yes(r,"all_six_target_pins","independent_restored_db_matches");flags(r,"reopen_authorized","production_authorized")
        flags(ex,"already_applied");yes(replay,"already_applied")
        need(ex["transaction_id"]==replay["transaction_id"] and ex["state_sha256"]==replay["state_sha256"],"executor replay")
        need(host["status"]=="PASS_QA_ACTUAL_APP_EXTERNAL_GATE" and host["target"]==PV and host["schema"]==13 and [host[k] for k in ("actual_old_http","actual_closed_http","actual_new_http")]==[200,403,200],"HTTP gate")
        yes(host,"actual_apache","same_webroot_before_and_after","owner_pins_verified_before_reopen")
        flags(host,"physical_shared_host_tested","production_authorized")
        routes.append({"origin":"35jc","route":route,"owner_executor":"exact lab pass"})
    q=load(root,"SOKNA-35JH-PUBLIC-CLEAN-RECEIPT","public-clean-receipt.json")
    need(q["status"]=="PASS_EXACT_CONTROLLED_CLEAN_HTTP" and q["sha256"]==PC and q["version"]==PV and {x["layout"] for x in q["layouts"]}=={"/","/public/menu"} and len(q["layouts"])==2,"Public clean exact")
    for x in q["layouts"]:
        yes(x,"setup","pairing","duplicate_install_rejected","signed_publish","emergency_ready")
        need(x["db_migrations"]==13 and x["protected_files_unchanged"]==6 and x["unpublished_menu_http_503"] is True and x["menu_http_200"] is True,"Public clean layout")
    flags(q,"old_host_update_authorized","production_cafe_authorized","actual_home_install_verified")
    yes(q,"requires_empty_separate_path_and_db_only") if "requires_empty_separate_path_and_db_only" in q else yes(q,"requires_empty_separate_path_and_db")
    return {"status":"PASS_EXACT_QA_EVIDENCE_HANDOFF_BLOCKED","source_sha256":SOURCE,"local":{"native_private_sha256":LU,"clean_sha256":LC,"native_cases":native,"clean_pass":True,"maintenance_verify_only":minimum,"actual_installed_binary_verified":False},"public":{"version":PV,"update_sha256":PU,"clean_sha256":PC,"routes":routes,"clean_layouts":["/","/public/menu"],"physical_host_verified":False},"source_approved":False,"production_authorized":False,"controlled_operator_delivery_authorized":False,"operator_package_created":False,"blockers":["authoritative release source/REG-003/HOLD approval","formal controlled delivery authorization and final operator identity","actual installed Maintenance binary and real preflight","independent field backup/restore and host acceptance","historical routes: cold owner lab evidence is not a qualified field executor","fresh Windows runtime lock not qualified"],"windows_policy":"KEEP"}
def main():
    root=P(sys.argv[1]);out=P(sys.argv[2])
    try:r=evaluate(root);rc=0
    except Exception as e:r={"status":"BLOCKED_EVIDENCE_GATE","reason":str(e),"source_approved":False,"production_authorized":False,"controlled_operator_delivery_authorized":False,"operator_package_created":False};rc=1
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(r,indent=2,ensure_ascii=False)+"\n")
    print(json.dumps(r,indent=2));return rc
if __name__=="__main__":sys.exit(main())
