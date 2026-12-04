#!/usr/bin/env python3
"""Parameterize the existing checkpoint61 QA-only bridge, never the product.
The real admission gate must refuse the unchanged noninstallable outer archive.
This component test is separate from full panel acceptance.
"""
import argparse,hashlib,io,json,os,pathlib,re,subprocess,sys,zipfile
P=pathlib.Path;HERE=P(__file__).resolve().parent
from qa_candidate import parameters,replay_parameters,need,sha,name,zipmap
H=lambda b:hashlib.sha256(b).hexdigest()
BLOB=lambda b:hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def load():
    p=json.loads((HERE/'current-native-qa-plan.json').read_bytes());raw=(HERE/'current-local-receipt.json').read_bytes();r=json.loads(raw);v=parameters(p,raw,'local');v.update(replay_parameters(json.loads((HERE/'current-local-replay.json').read_bytes()),raw))
    origins={x['id']:x['identity'] for x in p['local']['origins']};catalog=json.loads((HERE/'current-local-origins.json').read_bytes())
    need(set(origins)==set(catalog)=={'HB','GF'},'ORIGIN_CATALOG')
    for k,c in catalog.items():
        need(set(c)=={'run_id','artifact','file','sha256','ledger'} and type(c['run_id']) is int and c['run_id']>0 and sha(c['sha256']) and name(c['file']) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,199}',c['artifact']),'ORIGIN_DATA')
        need(type(c['ledger']) is int and c['ledger']==int(origins[k]['migration_head'].split('_',1)[0]),'ORIGIN_LEDGER')
    cases=p['local']['update_cases'];allowed={'none','APACHE_STOPPED','POINTER_SWITCHED','DATABASE_FORWARD_INTENT'}
    need(len(cases)==6 and len({(x['origin'],x['fault']) for x in cases})==6 and all(x['origin'] in origins and x['fault'] in allowed for x in cases),'CASE_MATRIX')
    need({(x['origin'],x['fault']) for x in cases}=={('HB','none'),('HB','APACHE_STOPPED'),('HB','POINTER_SWITCHED'),('GF','none'),('GF','APACHE_STOPPED'),('GF','DATABASE_FORWARD_INTENT')},'REQUIRED_CASES')
    need({x['local']['managed_tree_sha256'] for x in r['supported_baselines']}=={x['managed_tree_sha256'] for x in origins.values()},'ORIGIN_TREE_SET')
    matrix=[{**x,**catalog[x['origin']]} for x in cases]
    return p,r,v,origins,catalog,matrix

def verify_archives(target,base,origin,loaded):
    p,r,v,origins,catalog,matrix=loaded
    need(origin in origins and H(base.read_bytes())==catalog[origin]['sha256'],'ORIGIN_SHA')
    need(target.name==v['update_file'] and H(target.read_bytes())==v['update_sha256'],'TARGET_SHA')
    old=json.loads(zipmap(base.read_bytes())['release-set.json'])['targets']['local'];z=zipmap(target.read_bytes());m=json.loads(z['release-set.json'])
    need(m['for_install'] is False and m['production_pass'] is False and m['status']=='QA_ONLY_NOT_INSTALL' and m['signature'] is None,'QUARANTINE_REQUIRED')
    need(H(z['artifacts/local/web.zip'])==v['clean_sha256']==m['artifacts']['local-web']['sha256'],'INNER_SHA')
    need(m['targets']['local']==r['target'] and m['supported_baselines']==r['supported_baselines'],'TARGET_IDENTITY')
    keys=('release_id','version','managed_tree_sha256','schema_fingerprint','migration_head','authority_epoch_policy')
    need(all(old.get(k)==origins[origin].get(k) for k in keys),'ORIGIN_IDENTITY')
    return old,m

def immutable(root,path,blob):
    raw=subprocess.check_output(['git','show','HEAD:'+path],cwd=root)
    need(BLOB(raw)==blob,'REFERENCE_BLOB_DRIFT:'+path)
    return raw.decode('utf-8')
def change(s,old,new):
    need(s.count(old)==1,'HARNESS_ANCHOR_DRIFT:'+old[:90]);return s.replace(old,new)

def prepare(reference,native,loaded):
    need(os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('RUNNER_OS')=='Windows' and os.environ.get('SOKNA_R186_CI_ONLY')=='YES','DISPOSABLE_ONLY')
    p,r,v,origins,catalog,matrix=loaded;origin=os.environ['SOKNA_ORIGIN'];fault=os.environ['SOKNA_FAULT']
    need(any(x['origin']==origin and x['fault']==fault for x in matrix),'CASE_NOT_REGISTERED')
    base=P(os.environ['SOKNA_BASELINE_ZIP']);target=P(os.environ['SOKNA_CURRENT_QA_ZIP']);old,m=verify_archives(target,base,origin,loaded)
    need(os.environ['SOKNA_BASE_LEDGER']==str(catalog[origin]['ledger']),'BASE_LEDGER')
    need(os.environ['SOKNA_QA_PACKAGE_SHA']==v['update_sha256'],'NATIVE_PACKAGE_PIN')
    # The historical reference explicitly implements quarantine-only component QA.
    s=immutable(reference,'qa/checkpoint61/prepare_bridge.py','96eaa48abd92148e0597296424e33d73b1d88645')
    a=s.index('origins={');b=s.index('origin=os.environ["SOKNA_ORIGIN"]',a)
    s=s[:a]+'origins='+repr({k:(catalog[k]['sha256'],origins[k]['managed_tree_sha256']) for k in origins})+'\n'+s[b:]
    s=change(s,"assert target.name=='LOCAL-FINAL-FROZEN-QA-DO-NOT-INSTALL.zip'",'assert target.name=='+repr(v['update_file']))
    s=change(s,"assert H(target.read_bytes())=='63f7db98d092fc7f40b785fbae0864aab810e3d277598de0794bff0bc92809a5'",'assert H(target.read_bytes())=='+repr(v['update_sha256']))
    s=change(s,"assert origin in ('GE','R204')", "assert origin in origins")
    s=change(s,"assert (btree in {x['local']['managed_tree_sha256'] for x in m['supported_baselines']}) == (origin=='GE')", "assert {t for _,t in origins.values()}=={x['local']['managed_tree_sha256'] for x in m['supported_baselines']}")
    s=change(s,"assert H(web)==m['artifacts']['local-web']['sha256']", "assert H(web)==m['artifacts']['local-web']['sha256']=="+repr(v['clean_sha256']))
    s=change(s,"m['status']=='QUARANTINED_RELEASE_CANDIDATE'","m['status']=='QA_ONLY_NOT_INSTALL' and m['signature'] is None")
    # Remove archival unsupported-origin case, not a product admission rule.
    a=s.index("if origin=='R204':");b=s.index('\na=s.index(',a);s=s[:a]+s[b:]
    s=change(s,"$forward=$fault-in@('none','DATABASE_FORWARD_INTENT','POINTER_SWITCHED','COMMITTED')", "$forward=$fault -in @('none','DATABASE_FORWARD_INTENT','POINTER_SWITCHED','COMMITTED')" if v['update_sha256']=='a310b2f8dfec073ef82b80af8b0133d9d8e96aaf35ace2600fc1498fe7d89f22' else "$forward=$fault -in @('none','DATABASE_FORWARD_INTENT')")
    s=change(s,"$wantLedger=if($forward){'93'}", "$wantLedger=if($forward){'"+str(v['migration_count'])+"'}")
    # The corrected raw catalog fingerprint differs for BOTH origins. Keep
    # the existing backup and forward fence even when HB has no pending SQL.
    s=change(s,"$env:SOKNA_ORIGIN -ne 'GE'", "$true" if v['update_sha256']=='a310b2f8dfec073ef82b80af8b0133d9d8e96aaf35ace2600fc1498fe7d89f22' else "$env:SOKNA_ORIGIN -eq 'GF'")
    s=change(s,"archive_origin_only=($env:SOKNA_ORIGIN -eq 'R204')", "archive_origin_only=$false;actual_panel_activation_tested=$false;quarantine_stage_rejected=$true")
    compile(s,'generated_checkpoint61.py','exec')
    gen=reference/'qa/checkpoint61/prepare_current_quarantined.py';gen.write_text(s,encoding='utf-8')
    # Retain exact lower-level test and add an independent fail-closed admission test.
    h=immutable(reference,'qa/checkpoint61/BridgeHarness.cs','2f9dcd13100f9516cf7b0ef87b40f828d5999763')
    h=change(h,'var paths=new MaintenancePaths(Path.Combine(root,"Maintenance"));','''if(!root.StartsWith(Path.GetFullPath(Environment.GetEnvironmentVariable("RUNNER_TEMP")!)+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase))throw new InvalidOperationException("DISPOSABLE_ROOT_REQUIRED");
var paths=new MaintenancePaths(Path.Combine(root,"Maintenance"));''')
    h=change(h,'!="QUARANTINED_RELEASE_CANDIDATE"','!="QA_ONLY_NOT_INSTALL"')
    h=change(h,'actualSha!="63f7db98d092fc7f40b785fbae0864aab810e3d277598de0794bff0bc92809a5"','actualSha!=Environment.GetEnvironmentVariable("SOKNA_QA_PACKAGE_SHA")')
    anchor='            var source=args[7];'
    admission='''            // Exercise the real admission gate in a separate disposable sandbox.
            // Its refusal is required before proceeding with the pre-existing QA-only component test.
            var ap=new MaintenancePaths(Path.Combine(root,"qa-quarantine-admission"));
            Directory.CreateDirectory(ap.InboxRoot);
            var qin=Path.Combine(ap.InboxRoot,actualSha+".zip");File.Copy(archive,qin);
            var aid=new InstalledReleaseIdentity(baseline,null,"0.3.27","0.3.27",null,null);
            var verifier=new ReleaseSetVerifierStager(ap);var pre=verifier.VerifyOnly(qin,aid);
            if(pre.PackageSha256!=actualSha || !pre.ArtifactIntegrityVerified || pre.ExactBaselineVerified!=true || !pre.OperatorAuthorized || pre.SignatureVerified || pre.SignedInstallIntent || pre.PanelActivationReady || pre.StagePerformed || pre.ActivationPerformed || pre.DatabaseMutationPerformed)
                throw new InvalidDataException("QUARANTINE_PREFLIGHT_FLAGS");
            bool rejected=false;
            try{verifier.VerifyAndStage(qin,aid);}catch(InvalidDataException ex){if(ex.Message.Contains("RELEASE_SET_NOT_INSTALLABLE_STAGE_FORBIDDEN",StringComparison.OrdinalIgnoreCase))rejected=true;else throw;}
            if(!rejected || Directory.Exists(ap.StagingRoot) || File.Exists(ap.ReleaseSequenceStatePath))throw new InvalidDataException("QUARANTINE_STAGE_NOT_REJECTED");
            File.WriteAllText(Path.Combine(Environment.GetEnvironmentVariable("RUNNER_TEMP")!,"quarantine-admission-receipt.json"),JsonSerializer.Serialize(new{status="PASS",package_sha256=actualSha,origin=baseline.Version,preflight_only=true,stage_rejected=true,stage_or_sequence_created=false,actual_panel_activation_tested=false,distribution_authorized=false},AtomicFile.JsonOptions));
            Console.WriteLine("PASS real quarantined candidate admission refusal; no stage authorization");
'''
    h=change(h,anchor,admission+anchor)
    if v['update_sha256']=='a310b2f8dfec073ef82b80af8b0133d9d8e96aaf35ace2600fc1498fe7d89f22':
        need(h.count('"0.3.27","0.3.27"')==3,'FIXTURE_MAINTENANCE_VERSION_ANCHORS')
        version='0.3.29' if os.environ.get('SOKNA_FIXED_0329_EXACT')=='YES' else '0.3.28'
        h=h.replace('"0.3.27","0.3.27"',f'"{version}","{version}"')
    (native/'qa/sokna-r186/R186Harness.cs').write_text(h,encoding='utf-8')
    subprocess.run([sys.executable,str(gen)],cwd=reference,check=True)
    print('PASS registered QA-only native bridge preparation; product admission unchanged')

def load_seed_free():
    p,r,v,origins,catalog,matrix=load()
    version='3.0.0-g6.2-workspace.231hg-user-seed-free-qa-20261204'
    target={**r['target'],'version':version,'release_id':'sokna-qa-only-'+version,'managed_tree_sha256':'2db0e4ebb7a0e4faf9935d9e08165e8eb95443fd3a2893064659592bf8ac6b77','schema_fingerprint':'migration-ledger-sha256-v1:189ba1c5e62d07b4ed949f92b9e611bd17b505a664551afcad694928afb03a1b'}
    r={**r,'version':version,'target':target}
    v={**v,'version':version,'clean_file':'LOCAL-231HG-CLEAN-WEB-QA-NOT-INSTALL.zip','clean_sha256':'246ee20bc2e6e9ef9263056b10c87a89be70a34005432736323e9a37d7588b59','update_file':'LOCAL-231HG-HB-GF-UPDATE-0328-QA-NOT-INSTALL.zip','update_sha256':'a310b2f8dfec073ef82b80af8b0133d9d8e96aaf35ace2600fc1498fe7d89f22','parent_run_id':47287635733,'parent_artifact':'SOKNA-231HG-MIGRATION-CONTRACT-REBOUND-QA-NOT-INSTALL','parent_file':'LOCAL-231HG-HB-GF-UPDATE-0328-QA-NOT-INSTALL.zip'}
    if os.environ.get('SOKNA_SEED_FREE_FAULTS_ONLY')=='YES':
        # The corrected catalog changes the DB-forward fence for HB as well.
        # Do not rerun the already-passing two normal cases.
        normal=next(x for x in matrix if x['origin']=='HB' and x['fault']=='none')
        matrix=[x for x in matrix if x['fault']!='none']+[{**normal,'fault':'DATABASE_FORWARD_INTENT'}]
        need({(x['origin'],x['fault']) for x in matrix}=={('HB','APACHE_STOPPED'),('HB','POINTER_SWITCHED'),('HB','DATABASE_FORWARD_INTENT'),('GF','APACHE_STOPPED'),('GF','DATABASE_FORWARD_INTENT')},'SEED_FREE_FAULT_CASES')
    else:
        matrix=[x for x in matrix if x['fault']=='none']
        need(len(matrix)==2 and {x['origin'] for x in matrix}=={'HB','GF'},'SEED_FREE_CASES')
    return p,r,v,origins,catalog,matrix

def seed_free_account_assertions():
    # The existing component runner uses disposable MariaDB only.
    # Never print or export original account rows or credential hashes.
    path=P(os.environ['RUNNER_TEMP'])/'native-matrix.ps1'
    s=path.read_text(encoding='utf-8')
    s=change(s,"function Need([bool]$ok,[string]$code){if(-not $ok){throw ('R277_NATIVE_'+$code)}}","function Need([bool]$ok,[string]$code){if(-not $ok){Set-Content (Join-Path $env:RUNNER_TEMP 'seed-free-bridge-failure.txt') ('R277_NATIVE_'+$code);throw ('R277_NATIVE_'+$code)}}")
    s=change(s,'if($result -ne 0){throw "R277_NATIVE_COMMAND_EXIT_$result $exe"}','if($result -ne 0){Set-Content (Join-Path $env:RUNNER_TEMP "seed-free-bridge-failure.txt") ("R277_NATIVE_COMMAND_EXIT_"+$result);throw "R277_NATIVE_COMMAND_EXIT_$result $exe"}')
    anchor=" $backupSha=(Get-FileHash $backup -Algorithm SHA256).Hash.ToLowerInvariant()"
    before=r"""
 function AccountDigest([string]$schema){
   Need ($schema -in @('sokna_r186_exact','sokna_r3_independent_restore')) 'ACCOUNT_SCHEMA_NOT_FIXTURE'
   $query='SELECT * FROM users ORDER BY id; SELECT * FROM personnel ORDER BY id; SELECT * FROM remote_user_credentials ORDER BY user_id; SELECT * FROM user_capabilities ORDER BY user_id,capability; SELECT * FROM user_preparation_areas ORDER BY user_id,area_key;'
   $rows=& $mysql --no-defaults --protocol=tcp --host=127.0.0.1 "--port=$dbPort" --user=root --batch --skip-column-names --raw "--database=$schema" "--execute=$query"
   Need ($LASTEXITCODE-eq0) 'ACCOUNT_SNAPSHOT_FAILED'
   $bytes=[Text.Encoding]::UTF8.GetBytes([string]::Join("`n",[string[]]$rows))
   $sha=[Security.Cryptography.SHA256]::Create()
   try{return ([BitConverter]::ToString($sha.ComputeHash($bytes))).Replace('-','').ToLowerInvariant()}finally{$sha.Dispose()}
 }
 Set-Content (Join-Path $env:RUNNER_TEMP 'seed-free-bridge-phase.txt') 'BEFORE_ACCOUNT_SNAPSHOT'
 $accountBefore=AccountDigest 'sokna_r186_exact'
 Set-Content (Join-Path $env:RUNNER_TEMP 'seed-free-bridge-phase.txt') 'BEFORE_ACCOUNT_SNAPSHOT_COMPLETE'
"""
    s=change(s,anchor,anchor+before)
    a=" $restoredLedger=& $mysql --no-defaults --protocol=tcp --host=127.0.0.1 \"--port=$dbPort\" --user=root --skip-column-names --execute='SELECT COUNT(*) FROM sokna_r3_independent_restore.schema_migrations;'"
    need(s.count(a)==2,'ACCOUNT_RESTORE_ANCHORS')
    idx=s.rindex(a)
    s=s[:idx]+r""" Set-Content (Join-Path $env:RUNNER_TEMP 'seed-free-bridge-phase.txt') 'AFTER_ACTIVATION_ACCOUNT_CHECK'
 Need ((AccountDigest 'sokna_r186_exact')-ceq$accountBefore) 'ACCOUNT_ROWS_CHANGED'
 Need ((AccountDigest 'sokna_r3_independent_restore')-ceq$accountBefore) 'RESTORED_ACCOUNT_ROWS_CHANGED'
"""+s[idx:]
    s=change(s,"component_bridge_only=$true;archive_origin_only=","component_bridge_only=$true;account_rows_unchanged=$true;restored_account_rows_unchanged=$true;archive_origin_only=")
    path.write_text(s,encoding='utf-8')

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--github-output',type=P);a.add_argument('--reference-root',type=P);a.add_argument('--native-root',type=P);a.add_argument('--check-target',type=P);a.add_argument('--profile',choices=['bridge-only','controlled-panel','seed-free-bridge'],default='bridge-only');args=a.parse_args();loaded=load_seed_free() if args.profile=='seed-free-bridge' else load();p,r,v,origins,catalog,matrix=loaded
    if args.github_output:
        if args.profile=='controlled-panel':
            c=json.loads((HERE/'controlled-panel-evidence-receipt.json').read_bytes())
            need(c['status']=='PASS_EVIDENCE_REUSE_REVIEW_ONLY' and c['current_web_sha256']==v['clean_sha256'] and c['quarantine_sha256']==v['update_sha256'] and c['historical_engine_evidence_reused'] is True and c['new_controlled_outer_created'] is False and c['production_authorized'] is False and c['distribution_authorized'] is False and sha(c['expected_controlled_sha256']),'CONTROLLED_EVIDENCE_SCOPE')
            matrix=[x for x in matrix if x['fault']=='none'];need(len(matrix)==2,'REMAINING_CASES')
            v={**v,'expected_controlled_sha256':c['expected_controlled_sha256']}
        out={**v,'matrix':json.dumps({'include':matrix},separators=(',',':'))}
        with args.github_output.open('a',encoding='utf-8',newline='\n') as f:
            for k,x in out.items():
                if k in ('update_file','update_sha256','parent_run_id','parent_artifact','parent_file','migration_count','matrix','expected_controlled_sha256'):f.write(f'{k}={x}\n')
    elif args.reference_root and args.native_root:
        prepare(args.reference_root.resolve(),args.native_root.resolve(),loaded)
        if args.profile=='seed-free-bridge':seed_free_account_assertions()
        if os.environ.get('SOKNA_FIXED_0329_EXACT')=='YES':
            need(args.profile=='seed-free-bridge' and os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('RUNNER_OS')=='Windows','FIXED_ENGINE_QA_ONLY')
            path=P(os.environ['RUNNER_TEMP'])/'native-matrix.ps1'
            s=path.read_text(encoding='utf-8')
            # Match the generated PowerShell engine publish instruction by its
            # unique project reference; the historical generator varies arguments.
            lines=s.splitlines(keepends=True)
            matches=[i for i,line in enumerate(lines) if 'publish' in line.lower() and 'Sokna.Maintenance.UpdateEngine.csproj' in line]
            need(len(matches)==1,'FIXED_ENGINE_PUBLISH_LINE_COUNT:'+str(len(matches)))
            lines[matches[0]]=' # Preserve the already built and qualified 0329 engine.\n'
            s=''.join(lines)
            s=change(s,"$engine=Join-Path $build 'engine/SoknaMaintenanceUpdateEngine.exe'","$engine=Join-Path $env:SOKNA_FIXED_BIN_DIR 'SoknaMaintenanceUpdateEngine.exe'")
            path.write_text(s,encoding='utf-8')
    elif args.check_target:
        z=zipmap(args.check_target.read_bytes());m=json.loads(z['release-set.json']);need(H(args.check_target.read_bytes())==v['update_sha256'] and H(z['artifacts/local/web.zip'])==v['clean_sha256'],'TARGET_SHA');need(m['targets']['local']==r['target'] and m['for_install'] is False and m['production_pass'] is False and m['signature'] is None and m['status']=='QA_ONLY_NOT_INSTALL','TARGET_QUARANTINE');print(json.dumps({'status':'PASS_REGISTERED_MATRIX_AND_QUARANTINE_INPUT_ONLY','cases':len(matrix),'origins':sorted(origins),'target_sha256':v['update_sha256'],'native_acceptance':'NOT_RUN','distribution_authorized':False},indent=2))
    else:raise ValueError('MODE_REQUIRED')
if __name__=='__main__':main()
