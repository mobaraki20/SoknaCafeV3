<?php
declare(strict_types=1);
// Standalone read-only operator evidence tool. Keep outside the document root.
// Does not install, stage, activate, migrate, commit, change permissions or reopen traffic.
final class GateFailure extends RuntimeException {}
function gate(bool $ok,string $code):void {if(!$ok)throw new GateFailure($code);}
function canonicalDir(string $p):string {
    $p=rtrim($p,'/');
    gate($p!==''&&str_starts_with($p,'/')&&realpath($p)===$p&&is_dir($p)&&!is_link($p),'NON_CANONICAL_DIRECTORY');
    return $p;
}
function regular(string $p):string {
    clearstatcache(true,$p);
    gate(realpath($p)===$p&&is_file($p)&&!is_link($p)&&is_readable($p),'FILE_MISSING_OR_ALIAS');
    return $p;
}
function sha(string $p):string {$h=hash_file('sha256',regular($p));gate(is_string($h),'HASH_READ_FAILED');return $h;}
function readJson(string $p):array {$v=json_decode(file_get_contents(regular($p)),true,128,JSON_THROW_ON_ERROR);gate(is_array($v),'JSON_INVALID');return $v;}
function same(string $actual,string $expected,string $code):void {gate(hash_equals($expected,$actual),$code);}
const TARGET='3.0.0-g3.6-workspace.35jm-a23-59-r146-tone-qa-20261201';
const TREE='e9599d1a86f2f6617fd5423dff43ba4230dbdec538af0a19d38b3af10be8d20e';
const OWNER='src/Emergency/PublicTakeoverService.php';
const OWNER_OLD_SHA='100b9cd37384eea6828ed64ddfba9dac968e5912d6b62dafec2a66c55849e986';
const OWNER_NEW_SHA='948ac3beb554f5309950164eca5390342ad21681f9aa68631d7b31f0debcab45';
const CLEAN='8012c0e4d527993ca973e25eae53097b1905f0b67cab3c8b47e61fdf671fcfc8';
const OWNERZIP='81b219c331530a839ef39ff9aa5c7bc83083bb55ee44cabc029af03fdfbcfb7a';
if(PHP_SAPI!=='cli'){http_response_code(404);exit;}
if(getenv('GITHUB_ACTIONS')!=='true'||getenv('QA_DB_PASSWORD')!=='synthetic-a2329-ci-only'){fwrite(STDERR,"QA_ONLY_NO_OPERATOR_AUTHORIZATION\n");exit(2);}
if($argc!==5||!in_array($argv[1],['pending','terminal'],true)){
    fwrite(STDERR,"usage: php public-owner-readback.php pending|terminal /absolute/webroot /absolute/clean.zip /absolute/owner.zip\n");exit(2);
}
try {
    gate(PHP_OS_FAMILY==='Linux','LINUX_READBACK_SCOPE_ONLY');
    [$script,$mode,$root,$clean,$ownerZip]=$argv;$root=canonicalDir($root);
    $script=realpath($script);gate(is_string($script)&&!str_starts_with($script,$root.'/'),'TOOL_MUST_BE_OUTSIDE_WEBROOT');
    same(sha($clean),CLEAN,'CLEAN_ARCHIVE_DRIFT');same(sha($ownerZip),OWNERZIP,'OWNER_ARCHIVE_DRIFT');
    $z=new ZipArchive();gate($z->open($ownerZip)===true,'OWNER_ARCHIVE_INVALID');
    $o=json_decode($z->getFromName('OWNER-CONTRACT.json'),true,64,JSON_THROW_ON_ERROR);
    $candidate=$z->getFromName('candidate/'.OWNER);$z->close();
    gate($o['approved_scope']===OWNER&&$o['old_sha256']===OWNER_OLD_SHA&&$o['new_sha256']===OWNER_NEW_SHA&&count($o['protected_after'])===6&&count($o['protected_before'])===6&&is_string($candidate)&&hash('sha256',$candidate)===OWNER_NEW_SHA,'OWNER_CONTRACT_DRIFT');
    $ownerHash=sha($root.'/'.OWNER);
    gate(in_array($ownerHash,[OWNER_OLD_SHA,OWNER_NEW_SHA],true),'UNKNOWN_OWNER_BYTES');
    if($mode==='terminal')same($ownerHash,OWNER_NEW_SHA,'OWNER_TARGET_NOT_INSTALLED');
    $z=new ZipArchive();gate($z->open($clean)===true,'CLEAN_ARCHIVE_INVALID');
    $entries=[];$count=0;
    for($i=0;$i<$z->numFiles;$i++){
        $n=$z->getNameIndex($i);gate(is_string($n)&&$n!==''&&!str_starts_with($n,'/')&&!str_contains($n,'\\')&&!preg_match('~(^|/)\.\.?(/|$)~',$n)&&!isset($entries[$n]),'CLEAN_MEMBER_INVALID');
        $b=$z->getFromIndex($i);gate(is_string($b),'CLEAN_MEMBER_UNREADABLE');$h=hash('sha256',$b);$entries[$n]=$h;$count++;
        if($n===OWNER){same($h,OWNER_NEW_SHA,'CLEAN_OWNER_DRIFT');continue;}
        same(sha($root.'/'.$n),$h,'PRODUCT_FILE_MISMATCH');
    }
    $z->close();gate($count===259,'CLEAN_COUNT_MISMATCH');
    $pins=[];foreach($o['protected_after'] as $n=>$h){
        $pins[$n]=sha($root.'/'.$n);same($pins[$n],$n===OWNER?$ownerHash:$h,'PROTECTED_PIN_MISMATCH');
    }
    // Only load trusted, now byte-verified product code and the host's existing config.
    $configPath=regular($root.'/config.php');$installPath=regular($root.'/install.lock');$configHash=sha($configPath);$installHash=sha($installPath);
    $cfg=require $configPath;gate(is_array($cfg)&&is_string($cfg['app']['storage_dir']??null),'HOST_CONFIG_INVALID');
    $storage=canonicalDir($cfg['app']['storage_dir']);$stateDir=canonicalDir($storage.'/routine-update-v2');
    $lockPath=regular($storage.'/public-update-lifecycle.lock');$handle=fopen($lockPath,'rb');gate(is_resource($handle),'LIFECYCLE_LOCK_OPEN_FAILED');
    try{
        gate(flock($handle,LOCK_SH|LOCK_NB),'LIFECYCLE_BUSY');
        $statePath=regular($stateDir.'/state.json');$stateHash=sha($statePath);$raw=readJson($statePath);
        foreach(['src/Shared/IranTime.php','src/Core/Config.php','src/Core/Database.php','src/Core/Migrations.php','src/Emergency/PublicUpdateException.php','src/Update/RoutinePublicUpdateService.php'] as $n)require_once $root.'/'.$n;
        $db=Sokna\PublicEdge\Core\Database::connect(Sokna\PublicEdge\Core\Config::fromArray($cfg));
        $db->exec('START TRANSACTION READ ONLY');
        try{
            $m=new Sokna\PublicEdge\Core\Migrations($db,$root.'/database/migrations');
            $ledger=$m->verifiedAppliedVersions();$pending=$m->pendingVersions();
            $r=new Sokna\PublicEdge\Update\RoutinePublicUpdateService($root,$storage,$root.'/resources/update-trust-v1.json');
            $s=$r->snapshot();same($r->currentVersion(),TARGET,'VERSION_MISMATCH');same($r->managedTreeDigest(),TREE,'MANAGED_TREE_MISMATCH');
            gate(($s['db_forward_fence']??null)===null,'UNRESOLVED_FORWARD_FENCE');
            $tx=null;
            if($mode==='pending'){
                $p=$s['pending_verification'];gate(is_array($p)&&($p['version']??null)===TARGET&&($p['target_tree_sha256']??null)===TREE&&is_file($r->maintenanceLockPath())&&!is_link($r->maintenanceLockPath()),'NOT_PRE_DDL_PENDING');
                gate(in_array(count($ledger),[11,12],true)&&$pending===(count($ledger)===11?['0012_auth_snapshot_watermark','0013_verified_takeover_binding']:['0013_verified_takeover_binding']),'PRE_DDL_LEDGER_MISMATCH');
                $j=$s['activation_journal'];$tx=$p['transaction_id']??null;
                gate(is_string($tx)&&$tx!==''&&is_array($j)&&($j['transaction_id']??null)===$tx&&($j['phase']??null)==='pending_external_verification','LIFECYCLE_TRANSACTION_MISMATCH');
            }else{
                gate(($s['active_version']??null)===TARGET&&$s['managed_tree_matches_expected']===true&&$s['pending_verification']===null&&$s['activation_journal']===null&&$s['staged']===null&&!file_exists($r->maintenanceLockPath())&&!is_link($r->maintenanceLockPath()),'TERMINAL_STATE_MISMATCH');
                gate(count($ledger)===13&&$pending===[],'TERMINAL_LEDGER_MISMATCH');
            }
            $authorityPending=(int)$db->query("SELECT COUNT(*) FROM installation_takeovers WHERE status='pending' AND expires_at>UTC_TIMESTAMP()")->fetchColumn();
            $reenrollPending=(int)$db->query("SELECT COUNT(*) FROM installation_authority_reenrollments WHERE status='pending' AND expires_at>UTC_TIMESTAMP()")->fetchColumn();
            gate($authorityPending===0&&$reenrollPending===0,'UNRESOLVED_AUTHORITY_TRANSITION');
            same(sha($statePath),$stateHash,'STATE_CHANGED_DURING_READBACK');same(sha($configPath),$configHash,'CONFIG_CHANGED_DURING_READBACK');same(sha($installPath),$installHash,'INSTALL_LOCK_CHANGED_DURING_READBACK');
            foreach($pins as $n=>$h)same(sha($root.'/'.$n),$h,'PROTECTED_CHANGED_DURING_READBACK');
            $out=['status'=>$mode==='terminal'?'PASS_TERMINAL_READBACK':($ownerHash===OWNER_NEW_SHA?'PASS_PENDING_OWNER_APPLIED':'PASS_PENDING_OWNER_REQUIRED'),'version'=>TARGET,'managed_tree_sha256'=>TREE,'exact_product_files'=>$count,'owner_sha256'=>$ownerHash,'all_six_target_pins'=>$pins===$o['protected_after'],'protected_pins'=>$pins,'ledger_count'=>count($ledger),'pending_migrations'=>$pending,'transaction_id'=>$tx,'config_sha256'=>$configHash,'install_lock_sha256'=>$installHash,'state_sha256'=>$stateHash,'read_only'=>true,'external_writer_quiescence_verified'=>false,'independent_backup_verified'=>false,'reopen_authorized'=>false,'delivery_authorized'=>false,'production_authorized'=>false];
        }finally{$db->exec('ROLLBACK');}
    }finally{flock($handle,LOCK_UN);fclose($handle);}
    echo json_encode($out,JSON_PRETTY_PRINT|JSON_UNESCAPED_SLASHES|JSON_THROW_ON_ERROR),PHP_EOL;
}catch(GateFailure $e){fwrite(STDERR,$e->getMessage().PHP_EOL);exit(3);}
catch(Throwable $e){fwrite(STDERR,"READBACK_FAILED\n");exit(4);}
