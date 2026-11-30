<?php
declare(strict_types=1);
// Independent exact-owner transaction reference. Disposable QA only; not a web endpoint.
// No mutation of routine state, engine, DB or any other protected file.
if(PHP_SAPI!=='cli'||getenv('GITHUB_ACTIONS')!=='true'||getenv('QA_DB_PASSWORD')!=='synthetic-a2329-ci-only'||$argc!==3)exit(2);
[$script,$mode,$lab]=$argv;$lab=realpath($lab);
if(!$lab||dirname($lab)!==realpath(getenv('RUNNER_TEMP'))||basename($lab)!=='sokna-a23-29'||!in_array($mode,['apply','apply-cut','verify'],true))exit(2);
$web=$lab.'/old-web';$private=$lab.'/private';$candidate=$lab.'/candidate';
function need(bool $ok,string $code):void{if(!$ok)throw new RuntimeException($code);}
function readj(string $p):array{need(is_file($p)&&!is_link($p),'MISSING_OR_LINK');return json_decode(file_get_contents($p),true,128,JSON_THROW_ON_ERROR);}
function sha(string $p):string{clearstatcache(true,$p);need(is_file($p)&&!is_link($p),'MISSING_OR_LINK');$x=hash_file('sha256',$p);need(is_string($x),'HASH_FAILED');return $x;}
function pinned(string $root,array $pins):bool{foreach($pins as $n=>$h){if(sha($root.'/'.$n)!==$h)return false;}return true;}
function fp(PDO $db):array{
 $out=[];$names=$db->query("SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_TYPE='BASE TABLE' ORDER BY TABLE_NAME")->fetchAll(PDO::FETCH_COLUMN);
 foreach($names as $t){if($t==='schema_migrations')continue;$rows=$db->query('SELECT * FROM '.chr(96).str_replace(chr(96),chr(96).chr(96),$t).chr(96))->fetchAll(PDO::FETCH_ASSOC);$l=array_map(fn($r)=>json_encode($r,JSON_THROW_ON_ERROR),$rows);sort($l,SORT_STRING);$out[$t]=['count'=>count($l),'sha256'=>hash('sha256',implode("\n",$l))];}return $out;
}
function atomic(string $p,string $b,int $mode):void{
 $t=tempnam(dirname($p),'.a2335-');need(is_string($t),'TEMP_FAILED');
 try{$f=fopen($t,'wb');need(is_resource($f),'OPEN_FAILED');try{need(fwrite($f,$b)===strlen($b)&&fflush($f)&&fsync($f),'WRITE_FAILED');}finally{fclose($f);}
 need(chmod($t,$mode),'CHMOD_FAILED');need(rename($t,$p),'RENAME_FAILED');need(sha($p)===hash('sha256',$b),'READBACK_FAILED');}finally{if(is_file($t))unlink($t);}
}
function output(string $p,array $v):void{atomic($p,json_encode($v,JSON_PRETTY_PRINT|JSON_THROW_ON_ERROR)."\n",0600);}
try{
 need(realpath($web)===$web&&realpath($private)===$private,'PATH_NOT_CANONICAL');
 $q=readj($candidate.'/A23-49-FACTORY-INTAKE-RECEIPT.json');$o=$q['owner_contract'];$c=$q['public'];$c['version']='3.0.0-g3.6-workspace.35jh-controlled-operator-20261201';$c['tree']='3c5cf8058967aec77c7ff190c0367d620787dad35f7e196566e519ec478c7245';$n='src/Emergency/PublicTakeoverService.php';
 need($o['approved_scope']===$n&&$o['old_sha256']==='100b9cd37384eea6828ed64ddfba9dac968e5912d6b62dafec2a66c55849e986'&&$o['new_sha256']==='948ac3beb554f5309950164eca5390342ad21681f9aa68631d7b31f0debcab45','OWNER_CONTRACT_DRIFT');
 need($c['tree']==='3c5cf8058967aec77c7ff190c0367d620787dad35f7e196566e519ec478c7245'&&$c['version']==='3.0.0-g3.6-workspace.35jh-controlled-operator-20261201','TARGET_DRIFT');
 $zip=$candidate.'/PUBLIC-35JE-PROTECTED-OWNER-QA-NOT-INSTALL.zip';need(sha($zip)==='81b219c331530a839ef39ff9aa5c7bc83083bb55ee44cabc029af03fdfbcfb7a','OWNER_ARCHIVE_DRIFT');
 $z=new ZipArchive();need($z->open($zip)===true,'OWNER_ARCHIVE_INVALID');$raw=$z->getFromName('candidate/'.$n);$contract=json_decode($z->getFromName('OWNER-CONTRACT.json'),true,64,JSON_THROW_ON_ERROR);$z->close();need($contract===$o&&is_string($raw)&&hash('sha256',$raw)===$o['new_sha256'],'OWNER_BYTES_DRIFT');
 $backup=readj($lab.'/backup-receipt.json');$before=readj($lab.'/prior-fingerprint.json');
 need($backup['verified']===true&&$backup['schema_count']===12&&sha($lab.'/before.sql')===$backup['backup_sha256']&&sha($lab.'/owner-original.php')===$o['old_sha256'],'BACKUP_PROOF_INVALID');
 $lock=$private.'/public-update-lifecycle.lock';need(realpath($lock)===$lock&&!is_link($lock),'LIFECYCLE_LOCK_MISSING');
 $f=fopen($lock,'r+b');need(is_resource($f),'LOCK_OPEN_FAILED');
 try{
  need(flock($f,LOCK_EX|LOCK_NB),'LIFECYCLE_BUSY');
  // In this lab Apache denies ALL requests to this virtual host, including
  // direct emergency.php. This observation is not a general proof for other hosts.
  need(is_file($lab.'/external-quiet-verified.json')&&readj($lab.'/external-quiet-verified.json')['all_paths_denied']===true,'QUIET_WINDOW_EVIDENCE_MISSING');
  $cfg=require $web.'/config.php';need($cfg['db']['name']==='sokna_a2329_public'&&$cfg['app']['storage_dir']===$private,'DISPOSABLE_CONFIG_ONLY');
  require $web.'/bootstrap.php';$core=sokna_public_bootstrap($cfg);$db=$core->database();$m=$core->migrations();$r=$core->routinePublicUpdates();
  $stateFile=$private.'/routine-update-v2/state.json';$stateHash=sha($stateFile);$s=$r->snapshot();
  need($r->currentVersion()===$c['version']&&$r->managedTreeDigest()===$c['tree'],'TARGET_MANAGED_MISMATCH');
  need(sha($web.'/config.php')===$before['config']&&sha($web.'/install.lock')===$before['install'],'INSTALLATION_CHANGED');
  $dest=$web.'/'.$n;need(realpath(dirname($dest))===dirname($dest),'OWNER_PARENT_ALIAS');
  $actual=sha($dest);$others=$o['protected_after'];unset($others[$n]);need(count($others)===5&&pinned($web,$others),'OTHER_PROTECTED_PIN_MISMATCH');
  $ledger=count($m->verifiedAppliedVersions());
  if($mode==='verify'){
   need($actual===$o['new_sha256']&&pinned($web,$o['protected_after']),'OWNER_TARGET_NOT_INSTALLED');
   need($s['active_version']===$c['version']&&$s['managed_tree_matches_expected']===true&&$s['pending_verification']===null&&$s['db_forward_fence']===null&&$s['activation_journal']===null&&!is_file($r->maintenanceLockPath()),'MANAGED_COMMIT_NOT_TERMINAL');
   need($ledger===13&&$m->pendingVersions()===[],'SCHEMA_NOT_TERMINAL');
   output($lab.'/pre-reopen-receipt.json',['status'=>'PASS_QA_PRE_REOPEN','all_six_pins'=>true,'managed_tree'=>$c['tree'],'migrations'=>$ledger,'version'=>$c['version'],'state_sha256'=>$stateHash,'external_quiet_gate_required'=>true,'production_authorized'=>false]);
   echo "PASS six pins and actual terminal schema/state before reopen\n";exit;
  }
  $p=$s['pending_verification'];need(is_array($p)&&$p['version']===$c['version']&&$p['target_tree_sha256']===$c['tree']&&$s['db_forward_fence']===null&&is_file($r->maintenanceLockPath()),'NOT_PRE_DDL_PENDING');
  need($ledger===12&&$m->pendingVersions()===['0013_verified_takeover_binding'],'SCHEMA_BOUNDARY_MISMATCH');
  need(fp($db)===$before['rows'],'BUSINESS_CHANGED_BEFORE_OWNER');
  $independent=new PDO('mysql:host=127.0.0.1;port=3306;dbname=sokna_a2329_public_backup;charset=utf8mb4','root',getenv('QA_DB_PASSWORD'),[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
  need(fp($independent)===$before['rows'],'INDEPENDENT_RESTORE_PROOF_MISMATCH');
  need($actual===$o['old_sha256']||$actual===$o['new_sha256'],'OWNER_ORIGIN_MISMATCH');
  $already=$actual===$o['new_sha256'];
  if(!$already)atomic($dest,$raw,fileperms($dest)&0777);
  need(pinned($web,$o['protected_after'])&&sha($stateFile)===$stateHash,'OWNER_READBACK_FAILED');
  // Simulated interruption after durable rename and before receipt, on a disposable lab only.
  if($mode==='apply-cut'){echo "QA_CUT_AFTER_RENAME\n";exit(97);}
  output($lab.'/owner-transaction-receipt.json',['status'=>'PASS_QA_OWNER_PRE_DDL','transaction_id'=>$p['transaction_id'],'already_applied'=>$already,'state_sha256'=>$stateHash,'old_sha256'=>$o['old_sha256'],'new_sha256'=>$o['new_sha256'],'all_six_pins'=>true,'database_unchanged'=>true,'production_authorized'=>false]);
  echo "PASS owner atomic apply or idempotent restart\n";
 }finally{flock($f,LOCK_UN);fclose($f);}
}catch(Throwable $e){fwrite(STDERR,$e->getMessage().PHP_EOL);exit(3);}
