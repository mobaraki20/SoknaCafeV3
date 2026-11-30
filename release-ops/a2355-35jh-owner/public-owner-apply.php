<?php
declare(strict_types=1);
// Independent candidate for the single approved owner file. CLI only, outside webroot.
// Does not stage, activate, migrate, commit, change lifecycle state or reopen traffic.
// External quiet window, full backup and platform metadata require operator attestation.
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
const TARGET='3.0.0-g3.6-workspace.35jh-controlled-operator-20261201';
const TREE='3c5cf8058967aec77c7ff190c0367d620787dad35f7e196566e519ec478c7245';
const OWNER='src/Emergency/PublicTakeoverService.php';
const OWNER_OLD_SHA='100b9cd37384eea6828ed64ddfba9dac968e5912d6b62dafec2a66c55849e986';
const OWNER_NEW_SHA='948ac3beb554f5309950164eca5390342ad21681f9aa68631d7b31f0debcab45';
const CLEAN='01aec18acd9a54f1ea997efc28a94a2b78807ebe851c6958e4a6234e52002aa9';
const OWNERZIP='81b219c331530a839ef39ff9aa5c7bc83083bb55ee44cabc029af03fdfbcfb7a';
function databaseFingerprint(PDO $db):array {
    $tables=$db->query("SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_TYPE='BASE TABLE' ORDER BY TABLE_NAME")->fetchAll(PDO::FETCH_COLUMN);
    $out=[];
    foreach($tables as $t){
        $q=chr(96).str_replace(chr(96),chr(96).chr(96),$t).chr(96);
        $columns=$db->query('SHOW FULL COLUMNS FROM '.$q)->fetchAll(PDO::FETCH_ASSOC);
        $hashes=[];$rows=$db->query('SELECT * FROM '.$q);
        while($row=$rows->fetch(PDO::FETCH_ASSOC)){
            $hashes[]=hash('sha256',serialize($row));
            gate(count($hashes)<=250000,'TABLE_TOO_LARGE_FOR_VERIFIER');
        }
        sort($hashes,SORT_STRING);
        $out[$t]=[hash('sha256',serialize($columns)),count($hashes),hash('sha256',implode('',$hashes))];
    }
    return $out;
}
function replaceOwner(string $dest,string $raw):void {
    $st=stat(regular($dest));gate(is_array($st)&&$st['nlink']===1,'OWNER_FILE_METADATA_UNSUPPORTED');
    // No chown, permission escalation or metadata bypass. Refuse if a temp file cannot
    // use the exact uid/gid and ordinary mode. Operator must separately verify ACL/xattr.
    $tmp=tempnam(dirname($dest),'.sokna-owner-');gate(is_string($tmp),'TEMP_CREATE_FAILED');
    try{
        $f=fopen($tmp,'wb');gate(is_resource($f),'TEMP_OPEN_FAILED');
        try{gate(fwrite($f,$raw)===strlen($raw)&&fflush($f)&&fsync($f),'TEMP_WRITE_FAILED');}finally{fclose($f);}
        gate(chmod($tmp,$st['mode']&0777),'TEMP_MODE_FAILED');clearstatcache(true,$tmp);$ts=stat($tmp);
        gate(is_array($ts)&&$ts['uid']===$st['uid']&&$ts['gid']===$st['gid']&&($ts['mode']&0777)===($st['mode']&0777),'OWNER_METADATA_MISMATCH');
        same(sha($tmp),OWNER_NEW_SHA,'TEMP_SHA_MISMATCH');same(sha($dest),OWNER_OLD_SHA,'ORIGINAL_CHANGED');
        gate(rename($tmp,$dest),'ATOMIC_RENAME_FAILED');same(sha($dest),OWNER_NEW_SHA,'OWNER_RENAME_READBACK_FAILED');
    }finally{if(is_file($tmp))unlink($tmp);}
}
if(PHP_SAPI!=='cli'){http_response_code(404);exit;}
if(getenv('GITHUB_ACTIONS')!=='true'||getenv('QA_DB_PASSWORD')!=='synthetic-a2329-ci-only'){fwrite(STDERR,"QA_ONLY_NO_OPERATOR_AUTHORIZATION\n");exit(2);}
if($argc!==9||$argv[1]!=='apply'){
    fwrite(STDERR,"usage: php public-owner-readback.php apply /absolute/webroot /absolute/clean.zip /absolute/owner.zip /absolute/proof.json /absolute/backup.sql /absolute/old-owner.php /absolute/restored-db.json\n");exit(2);
}
try {
    gate(PHP_OS_FAMILY==='Linux','LINUX_READBACK_SCOPE_ONLY');
    [$script,$mode,$root,$clean,$ownerZip,$proofPath,$dump,$oldBackup,$restoreCfgPath]=$argv;$root=canonicalDir($root);
    $script=realpath($script);gate(is_string($script)&&!str_starts_with($script,$root.'/'),'TOOL_MUST_BE_OUTSIDE_WEBROOT');
    foreach([$proofPath,$dump,$oldBackup,$restoreCfgPath] as $p){
        regular($p);gate(!str_starts_with($p,$root.'/')&&(fileperms($p)&0077)===0,'PRIVATE_EVIDENCE_REQUIRED');
    }
    $proof=readJson($proofPath);$proofHash=sha($proofPath);$restoreConfigHash=sha($restoreCfgPath);
    gate(($proof['schema']??null)==='sokna-a23-42-owner-operator-attestation-v1'&&($proof['webroot']??null)===$root&&($proof['target_version']??null)===TARGET,'ATTESTATION_SCOPE_MISMATCH');
    foreach(['external_writer_quiet_confirmed','full_file_backup_verified','dump_restore_confirmed','file_metadata_compatibility_confirmed'] as $key)gate(($proof[$key]??null)===true,'OPERATOR_ATTESTATION_REQUIRED');
    same(sha($dump),(string)($proof['dump_sha256']??''),'DUMP_HASH_MISMATCH');
    same(sha($oldBackup),OWNER_OLD_SHA,'ORIGINAL_OWNER_BACKUP_MISMATCH');
    $restored=readJson($restoreCfgPath);gate(is_array($restored['db']??null)&&is_string($restored['db']['name']??null),'RESTORE_CONFIG_INVALID');
    same(sha($clean),CLEAN,'CLEAN_ARCHIVE_DRIFT');same(sha($ownerZip),OWNERZIP,'OWNER_ARCHIVE_DRIFT');
    $z=new ZipArchive();gate($z->open($ownerZip)===true,'OWNER_ARCHIVE_INVALID');
    $o=json_decode($z->getFromName('OWNER-CONTRACT.json'),true,64,JSON_THROW_ON_ERROR);
    $candidate=$z->getFromName('candidate/'.OWNER);$z->close();
    gate($o['approved_scope']===OWNER&&$o['old_sha256']===OWNER_OLD_SHA&&$o['new_sha256']===OWNER_NEW_SHA&&count($o['protected_after'])===6&&count($o['protected_before'])===6&&is_string($candidate)&&hash('sha256',$candidate)===OWNER_NEW_SHA,'OWNER_CONTRACT_DRIFT');
    $ownerHash=sha($root.'/'.OWNER);
    gate(in_array($ownerHash,[OWNER_OLD_SHA,OWNER_NEW_SHA],true),'UNKNOWN_OWNER_BYTES');
    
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
        gate(flock($handle,LOCK_EX|LOCK_NB),'LIFECYCLE_BUSY');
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
            if($mode==='apply'){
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
            gate($mode==='apply','APPLY_MODE_REQUIRED');
            same($stateHash,(string)($proof['state_sha256']??''),'STATE_ATTESTATION_MISMATCH');
            same($configHash,(string)($proof['config_sha256']??''),'CONFIG_ATTESTATION_MISMATCH');
            same($installHash,(string)($proof['install_lock_sha256']??''),'INSTALL_ATTESTATION_MISMATCH');
            gate($tx===($proof['transaction_id']??null),'TRANSACTION_ATTESTATION_MISMATCH');
            // Both connections are read-only. A separately restored schema must be different
            // from the active schema, and its complete table/column/row contents must match.
            $other=Sokna\PublicEdge\Core\Database::connect(Sokna\PublicEdge\Core\Config::fromArray($restored));
            $idq="SELECT CONCAT(@@hostname,':',@@port,':',DATABASE())";
            gate($db->query($idq)->fetchColumn()!==$other->query($idq)->fetchColumn(),'RESTORE_MUST_BE_INDEPENDENT');
            $other->exec('START TRANSACTION READ ONLY');
            try{
                $originFingerprint=databaseFingerprint($db);
                gate($originFingerprint===databaseFingerprint($other),'RESTORED_DATABASE_MISMATCH');
                same(sha($dump),(string)$proof['dump_sha256'],'DUMP_CHANGED');
                same(sha($proofPath),$proofHash,'ATTESTATION_CHANGED');same(sha($restoreCfgPath),$restoreConfigHash,'RESTORE_CONFIG_CHANGED');
                // Revalidate all product files after acquiring the exclusive lifecycle lock.
                foreach($entries as $n=>$h)same(sha($root.'/'.$n),$n===OWNER?$ownerHash:$h,'PRODUCT_CHANGED_UNDER_LOCK');
                same(sha($statePath),$stateHash,'STATE_CHANGED_UNDER_LOCK');
                $already=$ownerHash===OWNER_NEW_SHA;$dest=$root.'/'.OWNER;
                if(!$already)replaceOwner($dest,$candidate);
                foreach($o['protected_after'] as $n=>$h)same(sha($root.'/'.$n),$h,'TARGET_PIN_READBACK_FAILED');
                same(sha($statePath),$stateHash,'STATE_CHANGED_AFTER_OWNER');
                same(sha($configPath),$configHash,'CONFIG_CHANGED_AFTER_OWNER');
                same(sha($installPath),$installHash,'INSTALL_CHANGED_AFTER_OWNER');
                gate(databaseFingerprint($db)===$originFingerprint,'DATABASE_CHANGED_AFTER_OWNER');
                $out=['status'=>'PASS_OWNER_APPLY_PENDING_COMMIT','version'=>TARGET,'managed_tree_sha256'=>TREE,'transaction_id'=>$tx,'already_applied'=>$already,'owner_sha256'=>OWNER_NEW_SHA,'all_six_target_pins'=>true,'ledger_count'=>count($ledger),'pending_migrations'=>$pending,'state_sha256'=>$stateHash,'config_sha256'=>$configHash,'install_lock_sha256'=>$installHash,'independent_restored_db_matches'=>true,'operator_external_attestation_received'=>true,'external_writer_quiescence_independently_verified'=>false,'full_file_backup_independently_verified'=>false,'reopen_authorized'=>false,'production_authorized'=>false];
            }finally{$other->exec('ROLLBACK');}
        }finally{$db->exec('ROLLBACK');}
    }finally{flock($handle,LOCK_UN);fclose($handle);}
    echo json_encode($out,JSON_PRETTY_PRINT|JSON_UNESCAPED_SLASHES|JSON_THROW_ON_ERROR),PHP_EOL;
}catch(GateFailure $e){fwrite(STDERR,$e->getMessage().PHP_EOL);exit(3);}
catch(Throwable $e){fwrite(STDERR,"OWNER_APPLY_FAILED_KEEP_CLOSED\n");exit(4);}
