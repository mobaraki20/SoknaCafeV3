<?php
declare(strict_types=1);
// Disposable read-only status fixture. No DB, update, auth or commit is executed.
if($argc!==3)throw new RuntimeException('usage: php test_visibility.php <patched-source> <exact-231he-publisher.php>');
$code=realpath($argv[1]);$local=realpath($argv[2]);
if($code===false||$local===false||hash_file('sha256',$local)!=='268e45c71f0c3d280f3f1b8c90f6256f52834b6d21e5479cdb21af001cfbb9cf')throw new RuntimeException('fixture source pin mismatch');
foreach(['Core/PublicLifecycleAdmission','Emergency/PublicUpdateException','Update/RoutinePublicUpdateService','Update/IndependentEmergencyRoutineBridge','Health/PublicHealthService'] as $name)require $code.'/src/'.$name.'.php';
require $local;
use Sokna\PublicEdge\Update\RoutinePublicUpdateService as Owner;
use Sokna\PublicEdge\Update\IndependentEmergencyRoutineBridge as Bridge;
use Sokna\PublicEdge\Health\PublicHealthService as Health;
use Sokna\Local\Domain\PublicEdge\PublicEdgePublisherService as Local;
function ck(bool $b,string $label):void {if(!$b)throw new RuntimeException($label);echo "PASS $label\n";}
$dir=sys_get_temp_dir().'/sokna-release-visibility-'.bin2hex(random_bytes(6));$root=$dir.'/web';$storage=$dir.'/private';$sd=$storage.'/routine-update-v2';mkdir($root,0700,true);mkdir($sd,0700,true);
$source='0.0.0-fixture.1a';$target='0.0.0-fixture.1b';$tx='20261203-120000-0123456789';$rid='20261203-120000-01234567';file_put_contents($root.'/VERSION.txt',$target."\n");
$o=new Owner($root,$storage,$root.'/resources/update-trust-v1.json');$tree=$o->managedTreeDigest();$hash=hash('sha256','disposable staged-byte fixture');$stage=$sd.'/staged/'.$target.'/'.$hash;mkdir($stage,0700,true);file_put_contents($stage.'/package.zip','disposable staged-byte fixture');
$ctx=['transaction_id'=>$tx,'source_version'=>$source,'target_version'=>$target,'source_tree'=>hash('sha256','source fixture'),'target_tree'=>$tree,'package_sha256'=>$hash,'file_recovery_id'=>$rid];
$base=['format'=>'sokna-public-routine-update-state-v2','schema_version'=>2,'managed_tree_policy'=>'sokna-public-runtime-excluded-v1','active_version'=>$target,'previous_version'=>$source,'active_managed_tree_sha256'=>$tree,'active_product_tree_sha256'=>$tree,'lkg_recovery_id'=>$rid,'pending_verification'=>null,'activation_journal'=>null,'staged'=>null,'db_forward_fence'=>null,'history'=>[]];
$pending=$base+['lab_db_backup_unlock_tx'=>$tx,'lab_db_backup_unlock'=>['context'=>$ctx,'strict_multibaseline_v1'=>true,'external_readback_required'=>true]];
$path=$sd.'/state.json';$marker=$sd.'/activation.lock';$save=fn(array $s)=>file_put_contents($path,json_encode($s,JSON_THROW_ON_ERROR));$save($pending);file_put_contents($marker,json_encode(['format'=>'sokna-public-update-lock-v2','transaction_id'=>$tx,'version'=>$target]));$before=hash_file('sha256',$path);
$bridge=new Bridge($o,$storage,static fn()=>[],static fn()=>[]);
$s=$o->snapshot();ck($s['maintenance_release_pending']===true&&$s['managed_tree_matches_expected']===false&&$s['active_version']===$target&&$s['pending_verification']===null,'canonical ledger is truthful and unfinished');
$r=$o->reconcileExternalEmergencyActivation('fixture-status');ck($r['reason']==='maintenance_release_pending'&&$r['reconciled']===false,'status owner returns non-mutating pending state');ck(hash_file('sha256',$path)===$before&&is_file($marker),'status preserves ledger and marker');
$h=Health::routineLifecycleSummary($pending,$target);ck($h['pending_verification']===true&&$h['pending_version']===$target&&$h['maintenance_release_pending']===true,'health does not advertise complete release');
$v=$bridge->snapshot();ck($v['pending_verification']['transaction_id']===$tx&&$v['pending_verification']['version']===$v['current_version']&&$v['pending_verification']['target_tree_sha256']===$v['managed_tree_sha256']&&$v['managed_tree_matches_expected']===false,'existing Emergency console commit condition is visible');ck(hash_file('sha256',$path)===$before,'Emergency presentation preserves authoritative state');
ck(Local::pendingResumeIdentity(['routine_update'=>$s])===null,'exact frozen Local cannot identify postcommit-only continuation');
$ordinary=$base;$ordinary['active_version']=$source;$ordinary['active_product_tree_sha256']=$ctx['source_tree'];$ordinary['pending_verification']=['transaction_id'=>$tx,'version'=>$target,'previous_version'=>$source,'recovery_id'=>$rid,'target_tree_sha256'=>$tree,'strict_multibaseline_v1'=>true];$ordinary['activation_journal']=$ordinary['pending_verification']+['phase'=>'pending_external_verification'];$ordinary['staged']=['version'=>$target,'base_version'=>$source,'base_tree_sha256'=>$ctx['source_tree'],'target_tree_sha256'=>$tree,'package_sha256'=>$hash,'strict_multibaseline_v1'=>true];$save($ordinary);ck(Local::pendingResumeIdentity(['routine_update'=>$o->snapshot()])===['transaction_id'=>$tx,'version'=>$target,'tree'=>$tree,'package_sha256'=>$hash],'exact frozen Local still recognizes ordinary precommit resume');
$save($pending);unlink($marker);ck($bridge->snapshot()['pending_verification']['transaction_id']===$tx,'interruption after marker removal still appears pending');
$bad=$pending;unset($bad['lab_db_backup_unlock']);$save($bad);ck(Health::routineLifecycleSummary($bad,$target)['pending_verification']===true,'partial final-release state cannot report success');
try{$bridge->snapshot();throw new LogicException('malformed release accepted');}catch(RuntimeException $e){ck($e->getMessage()==='lab_backup_postcommit_state_invalid','malformed final-release state fails closed');}
$save($pending);file_put_contents($stage.'/package.zip','changed fixture bytes');try{$bridge->snapshot();throw new LogicException('changed stage accepted');}catch(RuntimeException $e){ck($e->getMessage()==='lab_backup_changed_stage','changed staged bytes fail closed');}
$save($base);ck($o->snapshot()['managed_tree_matches_expected']===true&&Health::routineLifecycleSummary($base,$target)['pending_verification']===false&&$bridge->snapshot()['pending_verification']===null,'completed canonical state still appears complete');
function clean(string $d):void{foreach(new FilesystemIterator($d,FilesystemIterator::SKIP_DOTS) as $p){if($p->isDir())clean($p->getPathname());else unlink($p->getPathname());}rmdir($d);}clean($dir);
echo "PASS READ_ONLY_CONTRACT_FIXTURE_NOT_NATIVE_DB_OR_HTTP\n";
