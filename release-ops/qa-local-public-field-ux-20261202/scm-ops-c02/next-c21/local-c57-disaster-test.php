<?php
declare(strict_types=1);
// Disposable actual Local install, encrypted export, and actual fresh-seed restore.
if(getenv('GITHUB_ACTIONS')!=='true'||getenv('SOKNA_QA_DISPOSABLE')!=='YES')exit(2);
$event=json_decode((string)file_get_contents((string)getenv('GITHUB_EVENT_PATH')),true,64,JSON_THROW_ON_ERROR);
if(str_contains((string)($event['head_commit']['message']??''),'[c64-bound-proof]')){
    require __DIR__.'/local-c64-bound-commit-native.php';exit(0);
}

$phase=$argv[1];$root=$argv[2];$db=$argv[3];$backup=$argv[4];$pass='C57-disposable-strong-passphrase';
function ok(bool $v,string $why):void{if(!$v)throw new RuntimeException($why);echo "PASS $why\n";}
require $root.'/Web/bootstrap.php';
$setup=new \Sokna\Local\Setup\BrowserSetupService($root,$root.'/Web');
$setup->installNew(['data_dir'=>$root.'/Data','db'=>['host'=>'127.0.0.1','port'=>'3306','name'=>$db,'user'=>'root','pass'=>'fixture-db-only'],'admin_user'=>'c57-owner','admin_password'=>'C57-disposable-owner-password','cafe_name'=>'C57 Cafe','table_count'=>2]);
$cfg=require $root.'/config.php';
$core=sokna_local_bootstrap($cfg);$pdo=$core->database();$service=$core->businessBackup();
ok((bool)$pdo->query("SELECT COUNT(*) FROM schema_migrations WHERE version='0098_disaster_print_archive'")->fetchColumn(),'MIGRATION_98');
if($phase==='source'){
    $token='fixture-old-token-c57-123456789-abcdef';
    $st=$pdo->prepare('INSERT INTO print_agents(name,token_hash,token_hint) VALUES(?,?,?)');$st->execute(['Historical printer',hash('sha256',$token),'fixture']);
    $agent=(int)$pdo->lastInsertId();
    $pdo->prepare("UPDATE print_destinations SET agent_id=?,windows_queue_name='C57 kitchen',active=1 WHERE destination_key='prep_shared'")->execute([$agent]);
    $st=$pdo->prepare("INSERT INTO print_jobs(public_token,idempotency_key,job_type,destination_key,status,payload_json,content_sha256,entity_type) VALUES(?,?,'test','prep_shared',?,'{}',?,'test')");
    foreach(['pending','submitted','reserved'] as $n=>$status)$st->execute([str_pad((string)($n+1),32,'0',STR_PAD_LEFT),'c57-original-'.$n,$status,hash('sha256','{}')]);
    $old=$core->printing()->authenticate($token);
    $claim=$core->printing()->claim($old,['request_id'=>'c57-old-request','agent_version'=>'6.2.13','protocol_version'=>4,'limit'=>1,'ready_destination_keys'=>['prep_shared']]);
    ok(count($claim['jobs'])===1,'NORMAL_SOURCE_CLAIM_WORKS');
    $oldAttempt=(int)$claim['jobs'][0]['attempt']['id'];
    $pdo->prepare("UPDATE print_attempts SET lease_expires_at=DATE_SUB(NOW(),INTERVAL 5 MINUTE) WHERE id=?")->execute([$oldAttempt]);
    file_put_contents(dirname($backup).'/old-attempt.json',json_encode(['agent'=>$agent,'attempt'=>$oldAttempt,'lease'=>$claim['jobs'][0]['attempt']['lease_token']]));

    ok((int)$pdo->query('SELECT COUNT(*) FROM print_jobs WHERE recovery_archived_at IS NOT NULL')->fetchColumn()===0,'NORMAL_SOURCE_NOT_ARCHIVED');
    $meta=$core->recoveryWorkspace()->create($pass,1,true);
    $created=$core->recoveryWorkspace()->path($meta['id']);
    ok(copy($created,$backup)&&hash_file('sha256',$backup)===$meta['sha256'],'EXISTING_ADMIN_WORKSPACE_EXPORT');
    $history=$core->recoveryWorkspace()->snapshot()['last_disaster_content_verification'];
    ok($meta['content_verified_at']!==null&&$history['id']===$meta['id']&&$history['current_content_verified']===false&&$history['operational_ready']===false,'HISTORICAL_VERIFICATION_WITHOUT_FALSE_READINESS');
    $i=$service->inspectEncrypted($backup,$pass);
    ok($meta['schema_version']===3&&$i['stream_verified']===true&&$i['target_ready']===false,'AUTHENTICATED_BACKUP_ON_LIVE_SOURCE');
    ok((int)$pdo->query('SELECT COUNT(*) FROM print_jobs WHERE recovery_archived_at IS NOT NULL')->fetchColumn()===0,'BACKUP_DOES_NOT_ARCHIVE_SOURCE');
}else{
    $i=$service->inspectEncrypted($backup,$pass);
    ok($i['target_ready']===true&&$i['stream_verified']===true,'FRESH_SEED_AND_STREAM_VERIFIED');
    try{$service->restoreEncryptedToEmptyTarget($backup,$pass,0);throw new RuntimeException('DEFAULT_ACCEPTED_DISASTER');}catch(\Sokna\Local\Domain\Recovery\RecoveryException $e){ok($e->errorCode==='disaster_mode_required','DEFAULT_MODE_REFUSES_DISASTER');}
    try{$service->restoreEncryptedToEmptyTarget($backup,'wrong-C57-disposable-passphrase',0,true);throw new RuntimeException('WRONG_PASSPHRASE_ACCEPTED');}catch(\Sokna\Local\Domain\Recovery\RecoveryException $e){ok(true,'WRONG_PASSPHRASE_REJECTED');}
    ok($service->inspectEncrypted($backup,$pass)['target_ready']===true,'FAILED_RESTORE_PRESERVED_FRESH_SEED');
    $out=$service->restoreEncryptedToEmptyTarget($backup,$pass,0,true);
    ok(($out['restored']??false)===true&&$out['disaster_print_archive']===true&&$out['operational_ready']===false,'DISASTER_TRANSACTION_RESTORED');
    ok((int)$pdo->query("SELECT COUNT(*) FROM print_jobs WHERE recovery_archived_at IS NOT NULL")->fetchColumn()===3,'ALL_OLD_JOBS_ARCHIVED');
    ok($pdo->query("SELECT status FROM print_jobs WHERE idempotency_key='c57-original-2'")->fetchColumn()==='reserved','NO_FALSE_TERMINAL_STATUS');
    ok((int)$pdo->query("SELECT COUNT(*) FROM print_claim_requests WHERE recovery_archived_at IS NOT NULL AND response_snapshot_json IS NULL")->fetchColumn()===1,'OLD_CLAIM_ARCHIVED_NO_CACHED_LEASE');
    ok((int)$pdo->query("SELECT COUNT(*) FROM print_agents WHERE active=1 AND retired_at IS NULL AND last_heartbeat_at IS NULL AND bridge_pairing_id IS NULL AND last_error='disaster_reenrollment_required' AND name='Historical printer'")->fetchColumn()===1,'IDENTITY_RETAINED_CREDENTIAL_INVALIDATED_NOT_READY');
    ok($pdo->query("SELECT windows_queue_name FROM print_destinations WHERE destination_key='prep_shared'")->fetchColumn()==='C57 kitchen','PRINTER_MAPPING_RETAINED');
    ok($pdo->query("SELECT setting_value FROM settings WHERE setting_key='installation.id'")->fetchColumn()===$cfg['installation']['id'],'TARGET_IDENTITY_RETAINED');
    ok($out['public_authority_fence_error']==='explicit_public_reenrollment_required','NO_PUBLIC_REMOTE_MUTATION');
    $printing=$core->printing();
    try{$printing->authenticate('fixture-old-token-c57-123456789-abcdef');throw new RuntimeException('OLD_BEARER_ACCEPTED');}catch(\Sokna\Local\Domain\Printing\PrintException $e){ok($e->errorCode==='unauthorized','OLD_BEARER_REJECTED');}
    $old=json_decode(file_get_contents(dirname($backup).'/old-attempt.json'),true);
    $oldAgent=['id'=>$old['agent']];
    try{$printing->claim($oldAgent,['request_id'=>'c57-old-request','agent_version'=>'6.2.13','protocol_version'=>4,'limit'=>1,'ready_destination_keys'=>['prep_shared']]);throw new RuntimeException('OLD_CLAIM_REPLAYED');}catch(\Sokna\Local\Domain\Printing\PrintException $e){ok($e->errorCode==='disaster_print_archived','OLD_CLAIM_REFUSED_EVEN_AT_SERVICE_BOUNDARY');}
    try{$printing->attemptStatus($oldAgent,['attempt_id'=>$old['attempt'],'lease_token'=>$old['lease']]);throw new RuntimeException('OLD_ATTEMPT_ACTIVE');}catch(\Sokna\Local\Domain\Printing\PrintException $e){ok($e->errorCode==='disaster_print_archived','OLD_ATTEMPT_REFUSED');}
    $admin=['id'=>(int)$pdo->query("SELECT id FROM users WHERE role='admin' ORDER BY id LIMIT 1")->fetchColumn()];
    $pair=$core->windowsServicesPairing();
    $admin['role']='admin';
    $ticket=$pair->createRotation($admin,(int)$old['agent']);
    $exchange=$pair->exchange($ticket['pairing_code'],'127.0.0.1');
    $newToken=$exchange['bundle']['print_agent_token'];
    try{$printing->authenticate($newToken);throw new RuntimeException('UNCONFIRMED_TOKEN_ACCEPTED');}catch(\Sokna\Local\Domain\Printing\PrintException $e){ok($e->errorCode==='unauthorized','NEW_TOKEN_REFUSED_BEFORE_CONFIRM');}
    $confirmed=$pair->confirm($ticket['pairing_code'],'127.0.0.1');
    $agent=$printing->authenticate($newToken);
    ok($confirmed['confirmed']===true&&(int)$agent['id']===(int)$old['agent'],'OFFICIAL_PAIRING_ROTATION_PRESERVES_AGENT_ID');
    ok((int)$pdo->query("SELECT agent_id FROM print_destinations WHERE destination_key='prep_shared'")->fetchColumn()===(int)$old['agent'],'DESTINATION_RETAINED_WITHOUT_RECONFIGURE');
    $printing->heartbeat($agent,['agent_version'=>'6.2.13','sqlite_health'=>'ok','printers'=>[['name'=>'C57 kitchen','automation_capable'=>true]]]);
    $pdo->beginTransaction();$newJob=$printing->enqueueTx('preparation_test','prep_shared',['schema'=>'sokna-print-document-v2','document_kind'=>'preparation','sections'=>[]],'print_test','c57-new',$admin['id'],'c57-new-print',false);$pdo->commit();
    $claim=$printing->claim($agent,['request_id'=>'c57-new-request','agent_version'=>'6.2.13','protocol_version'=>4,'limit'=>5,'ready_destination_keys'=>['prep_shared']]);
    ok(count($claim['jobs'])===1&&$claim['jobs'][0]['job']['id']===(int)$newJob['job_id'],'REENROLLED_SAME_AGENT_CLAIMS_ONLY_NEW_JOB');
    ok($pdo->query("SELECT state FROM print_attempts WHERE id=".(int)$old['attempt'])->fetchColumn()==='reserved','EXPIRED_ARCHIVED_ATTEMPT_NOT_REQUEUED');
    ok((int)$pdo->query("SELECT COUNT(*) FROM print_jobs WHERE recovery_archived_at IS NOT NULL")->fetchColumn()===3,'ARCHIVE_UNCHANGED_AFTER_NEW_CLAIM');
    $snap=$core->printManagement()->snapshot();
    ok(count($snap['active_jobs'])===1&&count($snap['history_jobs'])===3,'ACTIVE_HISTORY_SEPARATED');

}
