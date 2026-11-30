<?php
declare(strict_types=1);
// Isolated historical-origin compatibility matrix; not a deployable operator tool.
if(PHP_SAPI!=='cli'||getenv('GITHUB_ACTIONS')!=='true'||getenv('QA_DB_PASSWORD')!=='synthetic-cp116-ci-only'||$argc!==2)exit(2);
$lab=realpath(getenv('RUNNER_TEMP'));$web=$lab.'/old-web';$dir=$lab.'/candidate';$storage=$web.'/storage';$e=$lab.'/cc37b-receipts';$phase=$argv[1];
if(realpath($web)!==$web||!in_array(getenv('QA_ORIGIN'),['35ip','35iy','35jb'],true)||!in_array(getenv('QA_ROUTE'),['routine','emergency'],true))exit(2);
foreach(['src/Shared/IranTime.php','src/Emergency/PublicUpdateException.php','src/Update/RoutinePublicUpdateService.php','src/Core/Migrations.php','src/Core/SafeErrors.php','src/Health/PublicHealthService.php','src/Update/IndependentEmergencyRoutineBridge.php'] as $n)require $web.'/'.$n;
use Sokna\PublicEdge\Update\RoutinePublicUpdateService as Routine;
use Sokna\PublicEdge\Update\IndependentEmergencyRoutineBridge as Bridge;
use Sokna\PublicEdge\Core\Migrations;
use Sokna\PublicEdge\Health\PublicHealthService;
function ck($x,$n){if(!$x)throw new RuntimeException($n);echo "PASS $n\n";}
function H($p){clearstatcache(true,$p);ck(is_file($p)&&!is_link($p),'regular file '.basename($p));return hash_file('sha256',$p);}
function js($p){return json_decode(file_get_contents($p),true,128,JSON_THROW_ON_ERROR);}
function putj($p,$x){file_put_contents($p,json_encode($x,JSON_PRETTY_PRINT|JSON_THROW_ON_ERROR)."\n",LOCK_EX);}
function ident($n){return chr(96).str_replace(chr(96),chr(96).chr(96),$n).chr(96);}
function fp(PDO $db,?array $old=null):array{
 $out=[];$cols=$old===null?[]:array_map(fn($x)=>$x['columns'],$old);
 if($old===null){foreach($db->query("SELECT TABLE_NAME,COLUMN_NAME FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() ORDER BY TABLE_NAME,ORDINAL_POSITION")->fetchAll(PDO::FETCH_ASSOC) as $r){if($r['TABLE_NAME']!=='schema_migrations')$cols[$r['TABLE_NAME']][]=$r['COLUMN_NAME'];}}
 foreach($cols as $t=>$c){$rows=$db->query('SELECT '.implode(',',array_map('ident',$c)).' FROM '.ident($t))->fetchAll(PDO::FETCH_ASSOC);$l=array_map(fn($x)=>json_encode($x,JSON_THROW_ON_ERROR),$rows);sort($l,SORT_STRING);$out[$t]=['columns'=>$c,'count'=>count($l),'sha256'=>hash('sha256',implode("\n",$l))];}
 return $out;
}
function pins($root,$p){foreach($p as $n=>$h){if(!is_file($root.'/'.$n)||is_link($root.'/'.$n)||hash_file('sha256',$root.'/'.$n)!==$h)return false;}return true;}
$db=new PDO('mysql:host=127.0.0.1;port=3306;dbname=sokna_ci_cp107;charset=utf8mb4','root',getenv('QA_DB_PASSWORD'),[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
$m=new Migrations($db,$web.'/database/migrations');$h=new PublicHealthService($db,$web,$storage);$r=new Routine($web,$storage,$web.'/resources/update-trust-v1.json',fn()=>$h->status()['status']===200,fn()=>$m->migrate(),null,fn()=>$m->pendingVersions());$b=new Bridge($r,$storage,fn()=>$m->pendingVersions(),fn()=>$h->status()['body']);
$pkg=$dir.'/PUBLIC-35JH-UPDATE-QA-NOT-INSTALL.zip';$clean=$dir.'/PUBLIC-35JH-CLEAN-QA-NOT-INSTALL.zip';$ownerZip=$dir.'/PUBLIC-35JE-PROTECTED-OWNER-QA-NOT-INSTALL.zip';
$c=['version'=>'3.0.0-g3.6-workspace.35jh-controlled-operator-20261201','tree'=>'3c5cf8058967aec77c7ff190c0367d620787dad35f7e196566e519ec478c7245'];
$q=js($dir.'/A23-49-FACTORY-INTAKE-RECEIPT.json');$o=$q['owner_contract'];$owner=$o['approved_scope'];
ck(H($pkg)==='b468f497a312a54aaaa04b829403c9d9365fdbe30ab25cc13a050e963f8a214b'&&H($clean)==='01aec18acd9a54f1ea997efc28a94a2b78807ebe851c6958e4a6234e52002aa9'&&H($ownerZip)==='81b219c331530a839ef39ff9aa5c7bc83083bb55ee44cabc029af03fdfbcfb7a','exact frozen inputs');
// The prior owner ZIP supplies immutable lab transition bytes, not transferable operator authorization.
$z=new ZipArchive();ck($z->open($ownerZip)===true,'pinned independent owner reference');$contract=json_decode($z->getFromName('OWNER-CONTRACT.json'),true,128,JSON_THROW_ON_ERROR);
ck($contract['protected_before']===$o['protected_before']&&$contract['protected_after']===$o['protected_after']&&$contract['new_sha256']===$o['new_sha256']&&!$contract['delivery_authorized']&&!$contract['production_authorized'],'owner reference contract exact and unauthorized');$z->close();
$z=new ZipArchive();ck($z->open($clean)===true,'new exact clean owner target readback');foreach($o['protected_after'] as $n=>$sha)ck(hash('sha256',$z->getFromName($n))===$sha,'new clean pinned owner '.$n);$z->close();
$route=getenv('QA_ROUTE');$origin=getenv('QA_ORIGIN');$ledger=$origin==='35ip'?11:12;
$originPins=['35ip'=>'0adebb8a0888017289f843be9c9e109bb6710fca114e31fde74da027edd1f584','35iy'=>'c71ab6c235f72afdb9762cc5460a63731770c17086dafa290a21398037fabbe6','35jb'=>'e4eca22d180b57ad700ea24361a20f439b5372a8ae15f2e077eb7f0e8026339e'];
if($phase==='before'){
 $actualLedger=$db->query('SELECT version FROM schema_migrations ORDER BY version')->fetchAll(PDO::FETCH_COLUMN);$catalog=array_map(fn($p)=>pathinfo($p,PATHINFO_FILENAME),glob($web.'/database/migrations/*.sql'));sort($catalog,SORT_STRING);
 ck($actualLedger===$catalog&&count($actualLedger)===$ledger,'actual origin migration catalog and ledger exact');
 ck($r->managedTreeDigest()===$originPins[$origin]&&pins($web,$o['protected_before']),'exact historical qualified origin and all six protected pins');
 ck($b->snapshot()['managed_tree_matches_expected']===true,'actual origin ledger reconciled');
 putj($e.'/before.json',['rows'=>fp($db),'ledger'=>$ledger,'version'=>$r->currentVersion(),'tree'=>$r->managedTreeDigest()]);
 exit;
}
$before=js($e.'/before.json');
if($phase==='stage'){
 $backup=new PDO('mysql:host=127.0.0.1;port=3306;dbname=sokna_cp107_backup;charset=utf8mb4','root',getenv('QA_DB_PASSWORD'),[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
 ck(fp($backup)===$before['rows']&&fp($db)===$before['rows']&&count($backup->query('SELECT version FROM schema_migrations')->fetchAll())===$ledger,'independent backup restored and original database unchanged');
 $st=$route==='routine'?$r->stageUploadedDeltaZip($pkg,'qa-a2337',true):$b->stageUploadedZip($pkg,'qa-a2337');
 ck($st['package_sha256']===H($pkg)&&$st['version']===$c['version']&&$r->managedTreeDigest()===$before['tree'],'exact stage and no active mutation');
 $a=$route==='routine'?$r->activateStaged('qa-a2337'):$b->activateStaged('qa-a2337');
 ck(is_file($r->maintenanceLockPath())&&is_array($a['pending_verification'])&&$r->managedTreeDigest()===$c['tree']&&pins($web,$o['protected_before']),'actual activation pending with old protected pins');
 exit;
}
if($phase==='owner'){
 ck(fp($db)===$before['rows']&&count($m->verifiedAppliedVersions())===$ledger,'all prior rows unchanged before independent owner');
 $state=$storage.'/routine-update-v2/state.json';$lock=fopen($storage.'/public-update-lifecycle.lock','r+b');ck(flock($lock,LOCK_EX|LOCK_NB),'actual lifecycle lock');
 try{
  $sh=H($state);$s=$r->snapshot();ck(is_file($r->maintenanceLockPath())&&$s['db_forward_fence']===null&&is_array($s['pending_verification'])&&$r->managedTreeDigest()===$c['tree'],'pre-DDL fence and exact target');
  ck(pins($web,$o['protected_before']),'all six old pins');
  $z=new ZipArchive();ck($z->open($ownerZip)===true,'owner ZIP read');$raw=$z->getFromName('candidate/'.$owner);$z->close();ck(hash('sha256',$raw)===$o['new_sha256'],'authorized new owner exact bytes');
  $dest=$web.'/'.$owner;$tmp=tempnam(dirname($dest),'.qa-a2337-');$f=fopen($tmp,'wb');ck(fwrite($f,$raw)===strlen($raw)&&fflush($f)&&fsync($f),'atomic owner temp');fclose($f);chmod($tmp,fileperms($dest)&0777);ck(rename($tmp,$dest),'separate cold owner rename');
  ck(pins($web,$o['protected_after'])&&H($state)===$sh,'all six target pins and unchanged lifecycle state');
 }finally{flock($lock,LOCK_UN);fclose($lock);}
 exit;
}
if($phase==='commit'){
 ck(pins($web,$o['protected_after'])&&$r->managedTreeDigest()===$c['tree']&&is_file($r->maintenanceLockPath()),'fresh readback all protected and managed');
 $s=$route==='routine'?$r->commitActivation('qa-a2337',fn($v)=>$h->status()['body']):$b->commitPending('qa-a2337');
 ck($s['active_version']===$c['version']&&$s['managed_tree_matches_expected']===true&&$s['pending_verification']===null&&$s['db_forward_fence']===null&&!is_file($r->maintenanceLockPath()),'actual terminal managed commit');
 ck(count($m->verifiedAppliedVersions())===13&&$m->pendingVersions()===[],'all 13 migrations verified');
 // Compare the full prior column projection: newly added columns/tables do not change old rows.
 ck(fp($db,$before['rows'])===$before['rows'],'all preexisting table rows and columns preserved');
 ck(pins($web,$o['protected_after']),'six protected pins terminal');
 $z=new ZipArchive();ck($z->open($clean)===true,'exact clean read');for($i=0;$i<$z->numFiles;$i++){$n=$z->getNameIndex($i);ck(hash_file('sha256',$web.'/'.$n)===hash('sha256',$z->getFromIndex($i)),'clean parity '.$n);}ck($z->numFiles===259,'259 exact product files');$z->close();
 ck($m->migrate()===[],'idempotent migration');
 putj($e.'/route-receipt.json',['status'=>'PASS_HISTORICAL_COLD_ROUTE','origin'=>$origin,'route'=>$route,'source_tree'=>$before['tree'],'source_ledger'=>$ledger,'target_tree'=>$c['tree'],'target_ledger'=>13,'package_sha256'=>H($pkg),'all_six_pins'=>true,'old_rows_preserved'=>true,'independent_restore'=>true,'all_259_files'=>true,'fixture_prior_owner_repair'=>true,'target_version'=>$c['version'],'cold_owner_test_only'=>true,'operator_owner_executor_qualified'=>false,'actual_host'=>false,'production_authorized'=>false]);
 exit;
}
exit(2);