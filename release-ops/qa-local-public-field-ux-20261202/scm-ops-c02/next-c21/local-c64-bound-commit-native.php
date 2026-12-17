<?php
declare(strict_types=1);
// Disposable Linux MariaDB integration, not Windows/native package acceptance.
// This harness is reached only by the explicit C64 mode of the existing C57 lab.
if(PHP_SAPI!=='cli'||getenv('GITHUB_ACTIONS')!=='true'||getenv('RUNNER_ENVIRONMENT')!=='github-hosted'||getenv('SOKNA_QA_DISPOSABLE')!=='YES')exit(2);
[$self,$phase,$root,$db,$backup]=$argv;
$temp=realpath((string)getenv('RUNNER_TEMP'));
if(!is_string($temp)||$temp===''||realpath($root)!==$temp.'/'.$phase||$backup!==$temp.'/disaster.skbf'||!in_array($phase,['source','target'],true)||$db!=='c57_'.$phase)exit(3);
$pass='C64-synthetic-fixture-only-password';
function ck(bool $b,string $label):void {if(!$b)throw new RuntimeException($label);echo "PASS_C64 $label\n";}
require $root.'/Web/bootstrap.php';
$setup=new \Sokna\Local\Setup\BrowserSetupService($root,$root.'/Web');
$setup->installNew(['data_dir'=>$root.'/Data','db'=>['host'=>'127.0.0.1','port'=>'3306','name'=>$db,'user'=>'root','pass'=>'fixture-db-only'],'admin_user'=>'c64-owner','admin_password'=>'C64-disposable-owner-password','cafe_name'=>'C64 fixture','table_count'=>2]);
$cfg=require $root.'/config.php';$core=sokna_local_bootstrap($cfg);$pdo=$core->database();
ck($pdo->getAttribute(PDO::ATTR_DRIVER_NAME)==='mysql'&&str_contains(strtolower((string)$pdo->query('SELECT VERSION()')->fetchColumn()),'mariadb')&&$pdo->query('SELECT DATABASE()')->fetchColumn()===$db,'real_mariadb_fixture');
ck((int)$pdo->query('SELECT COUNT(*) FROM schema_migrations')->fetchColumn()===98,'exact_migration_ledger_count');
if($phase==='source'){
    $token='fixture-old-token-c64-123456789-abcdef';
    $pdo->prepare('INSERT INTO print_agents(name,token_hash,token_hint) VALUES(?,?,?)')->execute(['C64 historical printer',hash('sha256',$token),'fixture']);$agent=(int)$pdo->lastInsertId();
    $pdo->prepare("UPDATE print_destinations SET agent_id=?,windows_queue_name='C64 lab printer',active=1 WHERE destination_key='prep_shared'")->execute([$agent]);
    $pdo->prepare("INSERT INTO print_jobs(public_token,idempotency_key,job_type,destination_key,status,payload_json,content_sha256,entity_type) VALUES(?,'c64-old-print','test','prep_shared','pending','{}',?,'test')")->execute([str_repeat('6',32),hash('sha256','{}')]);
    $pdo->exec("INSERT INTO settings(setting_key,setting_value) VALUES('qa.c64.restore.marker','preserve-6417')");
    $clock=$core->businessClock()->assignment();$table=(int)$pdo->query('SELECT id FROM cafe_tables ORDER BY id LIMIT 1')->fetchColumn();
    $pdo->prepare("INSERT INTO table_sessions(public_token,table_id,status,live_table_guard,business_date,business_shift_key,business_shift_label,business_cutoff_snapshot) VALUES(?,?,'active',?,?,?,?,?)")->execute(['qa-c64-session',$table,$table,$clock['business_date'],$clock['shift_key'],$clock['shift_label'],$clock['cutoff']]);$sid=(int)$pdo->lastInsertId();
    $pdo->exec("INSERT INTO categories(category_key,name) VALUES('qa-c64-cat','QA C64 category')");$cat=(int)$pdo->lastInsertId();
    $pdo->prepare("INSERT INTO items(item_code,category_id,name,price) VALUES('QA-C64-ITEM',?,'QA C64 item',100000)")->execute([$cat]);$item=(int)$pdo->lastInsertId();
    $pdo->prepare("INSERT INTO orders(public_code,client_token,table_id,session_id,order_source,status,total_amount,business_order_number,business_date,business_shift_key,business_shift_label,business_cutoff_snapshot) VALUES('qa-c64-order','qa-c64-token',?,?,'staff','accounted',200000,64001,?,?,?,?)")->execute([$table,$sid,$clock['business_date'],$clock['shift_key'],$clock['shift_label'],$clock['cutoff']]);$oid=(int)$pdo->lastInsertId();
    $pdo->prepare("INSERT INTO order_items(order_id,item_id,item_name,unit_price,quantity,ordered_quantity,preparation_station,line_total) VALUES(?,?,'QA C64 item',100000,2,2,'hot_bar',200000)")->execute([$oid,$item]);$line=(int)$pdo->lastInsertId();
    $actor=['id'=>(int)$pdo->query("SELECT id FROM users WHERE role='admin' ORDER BY id LIMIT 1")->fetchColumn(),'role'=>'admin'];
    $core->tax()->setEnabled(false,$actor);$a=$core->settlements()->account($sid);
    $args=['session_id'=>$sid,'expected_session_id'=>$sid,'expected_remaining_total'=>$a['remaining_total'],'expected_signature'=>$a['signature'],'mode'=>'itemized','destination'=>'direct','selection'=>[['order_item_id'=>$line,'quantity'=>1]],'request_id'=>'qa-c64-settle','print_receipt'=>false];
    $review=$core->settlements()->review($args,$actor);$args['tenders']=[['type'=>'cash','amount'=>$review['total']]];$settled=$core->settlements()->settle($args,$actor);ck((int)($settled['settlement_id']??0)>0,'source_actual_finance');
    if(!is_dir($root.'/Data/guest-media'))mkdir($root.'/Data/guest-media',0700,true);
    file_put_contents($root.'/Data/guest-media/c64-fixture.txt','C64 synthetic media witness');
    $meta=$core->recoveryWorkspace()->create($pass,1,true);$created=$core->recoveryWorkspace()->path($meta['id']);
    ck(copy($created,$backup)&&hash_file('sha256',$backup)===$meta['sha256'],'new_exact_engine_synthetic_export');
    exit(0);
}
$sha=hash_file('sha256',$backup);$target=$cfg['installation']['id'];$tx=bin2hex(random_bytes(16));
$cli=$root.'/Web/tools/restore-business-backup.php';$reconcile=$root.'/Web/tools/reconcile-interrupted-backup.php';
$base=['--confirm-services-stopped','--target-installation='.$target,'--input='.$backup,'--sha256='.$sha,'--restore-transaction='.$tx,'--passphrase-stdin'];
function spawn(array $cmd,string $input):array {
    $p=proc_open($cmd,[0=>['pipe','r'],1=>['pipe','w'],2=>['pipe','w']],$pipes,null,null,['bypass_shell'=>true]);if(!is_resource($p))throw new RuntimeException('fixture_child_start');
    fwrite($pipes[0],$input);fclose($pipes[0]);stream_set_blocking($pipes[1],false);stream_set_blocking($pipes[2],false);return [$p,$pipes];
}
function finish(array $c,int $timeout=180):array {
    [$p,$pipes]=$c;$out='';$err='';$deadline=microtime(true)+$timeout;
    try{while(true){$out.=stream_get_contents($pipes[1]);$err.=stream_get_contents($pipes[2]);$s=proc_get_status($p);if(!$s['running']){$exit=$s['exitcode'];break;}if(microtime(true)>$deadline){proc_terminate($p,9);throw new RuntimeException('fixture_child_timeout');}usleep(25000);}
      $out.=stream_get_contents($pipes[1]);$err.=stream_get_contents($pipes[2]);
    }finally{fclose($pipes[1]);fclose($pipes[2]);$close=proc_close($p);}return ['exit'=>$exit<0?$close:$exit,'out'=>json_decode($out,true),'err'=>json_decode($err,true)];
}
function runCli(array $cmd,string $input):array{return finish(spawn($cmd,$input));}
function code(array $r):string{return (string)($r['err']['code']??'UNKNOWN');}
function verify(array $base,string $cli,string $pass):array{return runCli([PHP_BINARY,$cli,'verify-disaster-commit',...$base],$pass);}
$seed=$root.'/Data/recovery-fresh-seed-v1.json';$seedSha=hash_file('sha256',$seed);ck(is_string($seedSha),'original_seed_receipt_present');
// Actual precommit interruption: a disposable-only trigger pauses an old print row
// insert while the real restore transaction is active. No product test hook.
$gate='c64-mid-'.bin2hex(random_bytes(8));
$pdo->exec("CREATE TRIGGER c64_fixture_pause BEFORE INSERT ON print_jobs FOR EACH ROW BEGIN IF NEW.idempotency_key='c64-old-print' THEN SET @c64_gate=GET_LOCK('{$gate}',120); END IF; END");
ck((int)$pdo->query("SELECT GET_LOCK('{$gate}',0)")->fetchColumn()===1,'mid_restore_gate_owned');
$child=null;$seen=false;
try{
 $child=spawn([PHP_BINARY,$cli,'restore-disaster',...$base],$pass);$deadline=microtime(true)+120;
 while(microtime(true)<$deadline){$p=$pdo->query("SELECT ID FROM information_schema.PROCESSLIST WHERE DB='c57_target' AND ID<>CONNECTION_ID() AND LOWER(COALESCE(STATE,'')) LIKE '%user lock%'")->fetchAll(PDO::FETCH_COLUMN);if(count($p)===1){$id=(int)$p[0];$seen=true;break;}if(!proc_get_status($child[0])['running'])throw new RuntimeException('restore_exited_before_gate');usleep(100000);}
 ck($seen&&count(glob($seed.'.used-*'))===1,'active_restore_paused_inside_real_transaction');
 ck(proc_terminate($child[0],9),'restore_php_process_killed');
 $pdo->exec('KILL CONNECTION '.(int)$id);
 $killed=finish($child);$child=null;ck($killed['exit']!==0,'restore_process_nonzero_after_kill');
}finally{
 if($child!==null){proc_terminate($child[0],9);finish($child);}
 $pdo->query("SELECT RELEASE_LOCK('{$gate}')")->closeCursor();$pdo->exec('DROP TRIGGER c64_fixture_pause');
}
ck((int)$pdo->query("SELECT COUNT(*) FROM settings WHERE setting_key IN ('qa.c64.restore.marker','recovery.disaster.commit_v1')")->fetchColumn()===0,'real_transaction_rollback_no_commit_witness');
$rejected=verify($base,$cli,$pass);ck($rejected['exit']!==0&&code($rejected)==='restore_commit_not_proven','positive_commit_refused_after_actual_kill');
$rb=runCli([PHP_BINARY,$reconcile,'--confirm-services-stopped'],'');ck($rb['exit']===0&&($rb['out']['reconciliation']['reconciled']??false)===true&&hash_file('sha256',$seed)===$seedSha,'existing_offline_reconcile_rearmed_exact_seed');
// Retry is explicit after proven rollback. The fixture journal represents the
// Windows boundary; real Windows GUI orchestration remains a separate test.
$journal=$temp.'/c64-fixture-journal.json';file_put_contents($journal,json_encode(['phase'=>'restore_started','transaction_id'=>$tx,'source_sha256'=>$sha,'target_installation_id'=>$target]));
$worker=$temp.'/c64-after-commit-wrapper.php';$signal=$temp.'/c64-after-commit.signal';
file_put_contents($worker, <<<'WRAPPER'
<?php
$cmd=json_decode($argv[1],true,32,JSON_THROW_ON_ERROR);$signal=$argv[2];$secret=stream_get_contents(STDIN);$p=proc_open($cmd,[0=>['pipe','r'],1=>['pipe','w'],2=>['pipe','w']],$pipes,null,null,['bypass_shell'=>true]);fwrite($pipes[0],$secret);fclose($pipes[0]);unset($secret);$o=stream_get_contents($pipes[1]);$e=stream_get_contents($pipes[2]);fclose($pipes[1]);fclose($pipes[2]);$exit=proc_close($p);$r=json_decode($o,true);if($exit!==0||($r['restored']??false)!==true){fwrite(STDERR,$e);exit(4);}file_put_contents($signal,'committed');sleep(120);exit(5);
WRAPPER
);
$child=spawn([PHP_BINARY,$worker,json_encode([PHP_BINARY,$cli,'restore-disaster',...$base]),$signal],$pass);$deadline=microtime(true)+180;
try{while(!is_file($signal)&&microtime(true)<$deadline){if(!proc_get_status($child[0])['running'])throw new RuntimeException('wrapper_exited_before_commit_signal');usleep(100000);}
 ck(is_file($signal),'actual_cli_commit_returned_before_journal_write');ck(proc_terminate($child[0],9),'caller_killed_after_commit_before_journal');$killed=finish($child);$child=null;
}finally{if($child!==null){proc_terminate($child[0],9);finish($child);}}
ck(json_decode(file_get_contents($journal),true)['phase']==='restore_started','journal_still_uncommitted_after_caller_kill');
$proof=verify($base,$cli,$pass);ck($proof['exit']===0&&($proof['out']['commit_proven']??false)===true&&$proof['out']['transaction_id']===$tx&&$proof['out']['source_sha256']===$sha&&$proof['out']['target_installation_id']===$target&&$proof['out']['operational_ready']===false,'real_bound_commit_recovered_without_replay');
ck(verify($base,$cli,$pass)['out']===$proof['out'],'idempotent_positive_commit_proof');
ck((int)$pdo->query("SELECT COUNT(*) FROM print_jobs WHERE idempotency_key='c64-old-print' AND recovery_archived_at IS NOT NULL")->fetchColumn()===1,'old_print_archived_once');
ck((int)$pdo->query("SELECT COUNT(*) FROM settlement_records")->fetchColumn()>0&&$pdo->query("SELECT setting_value FROM settings WHERE setting_key='qa.c64.restore.marker'")->fetchColumn()==='preserve-6417','actual_restored_finance_and_setting');
ck(hash_file('sha256',$root.'/Data/guest-media/c64-fixture.txt')===hash('sha256','C64 synthetic media witness'),'actual_restored_media');
$wrong=array_map(fn($arg)=>str_starts_with($arg,'--restore-transaction=')?'--restore-transaction='.str_repeat('f',32):$arg,$base);$bad=verify($wrong,$cli,$pass);ck($bad['exit']!==0&&code($bad)==='restore_commit_not_proven','wrong_journal_transaction_rejected');
$dup=runCli([PHP_BINARY,$cli,'restore-disaster',...$base],$pass);ck($dup['exit']!==0,'duplicate_restore_refused_after_commit');
ck(verify($base,$cli,$pass)['out']===$proof['out'],'proof_unchanged_after_duplicate_refusal');
file_put_contents($journal,json_encode(['phase'=>'local_restore_committed_pairing_pending','transaction_id'=>$tx,'source_sha256'=>$sha,'target_installation_id'=>$target]));
echo json_encode(['status'=>'PASS_C64_REAL_MARIADB_BOUND_COMMIT_SCOPE','real_mid_restore_process_kill'=>true,'post_commit_caller_kill'=>true,'windows_gui_tested'=>false,'pairing_tested'=>false,'operational_ready'=>false,'production_authorized'=>false],JSON_THROW_ON_ERROR).PHP_EOL;
