<?php
declare(strict_types=1);
// Disposable transport-double test. No network, authentication or DB execution.
namespace Sokna\Local\Domain\PublicEdge {
 final class PublicEdgeSyncClient {
  public array $calls=[];
  public array $statusQueue=[]; public array $healthQueue=[]; public bool $failCommit=false;
  public function diagnosticCacheBinding():string{return '';}
  public function post(string $path,array $payload,int $timeout=10):array {
   $this->calls[]=[$path,$payload];
   if($path==='/api/v1/local/update/status')return ['body'=>array_shift($this->statusQueue)];
   if(!in_array($path,['/api/v1/local/update/v2/commit','/api/v1/local/update/v3/commit'],true))throw new \LogicException('unexpected action');
   if($this->failCommit)throw new PublicEdgeSyncException('fixture_transport_failed','fixture',503,'','transport');
   return ['body'=>['ok'=>true]];
  }
  public function health():array{$this->calls[]=['health',[]];return ['body'=>array_shift($this->healthQueue)];}
 }
}
namespace Sokna\Local\Core {
 final class Observability {
  public function runtimeDir():string{return sys_get_temp_dir();}
  public function readJsonFile(string $p):array{return [];}
  public function logEvent(...$args):void{}
 }
}
namespace {
 use Sokna\PublicEdge\Update\RoutinePublicUpdateService as Owner;
 use Sokna\PublicEdge\Emergency\PublicUpdateException as OwnerError;
 use Sokna\Local\Domain\PublicEdge\PublicEdgePublisherService as Local;
 use Sokna\Local\Domain\PublicEdge\PublicEdgeSyncClient as Client;
 use Sokna\Local\Domain\PublicEdge\PublicEdgeSyncException as LocalError;
 use Sokna\Local\Core\Observability;
 if($argc!==3)throw new \RuntimeException('usage: php test_resume.php <public-root> <local-root>');
 $pub=realpath($argv[1]);$loc=realpath($argv[2]);
 foreach(['Core/PublicLifecycleAdmission','Emergency/PublicUpdateException','Update/RoutinePublicUpdateService','Update/IndependentEmergencyRoutineBridge','Health/PublicHealthService'] as $name)require $pub.'/src/'.$name.'.php';
 require $loc.'/src/Domain/PublicEdge/PublicEdgeSyncException.php';require $loc.'/src/Domain/PublicEdge/PublicEdgePublisherService.php';
 function ck(bool $b,string $label):void{if(!$b)throw new \RuntimeException($label);echo "PASS $label\n";}
 function error(callable $work,string $expected):void{try{$work();}catch(LocalError|OwnerError $e){ck($e->errorCode===$expected,'reject '.$expected);return;}throw new \RuntimeException('expected rejection');}
 function clean(string $d):void{foreach(new \FilesystemIterator($d,\FilesystemIterator::SKIP_DOTS) as $p){if($p->isDir())clean($p->getPathname());else unlink($p->getPathname());}rmdir($d);}
 $dir=sys_get_temp_dir().'/sokna-local-final-release-'.bin2hex(random_bytes(6));$root=$dir.'/web';$storage=$dir.'/private';$sd=$storage.'/routine-update-v2';mkdir($root,0700,true);mkdir($sd,0700,true);
 $source='0.0.0-fixture.1a';$target='0.0.0-fixture.1b';$tx='20261203-120000-0123456789';$rid='20261203-120000-01234567';file_put_contents($root.'/VERSION.txt',$target."\n");
 try {
  $o=new Owner($root,$storage,$root.'/resources/update-trust-v1.json');$tree=$o->managedTreeDigest();$raw='disposable staged-byte fixture';$hash=hash('sha256',$raw);$stage=$sd.'/staged/'.$target.'/'.$hash;mkdir($stage,0700,true);file_put_contents($stage.'/package.zip',$raw);
  $ctx=['transaction_id'=>$tx,'source_version'=>$source,'target_version'=>$target,'source_tree'=>hash('sha256','source fixture'),'target_tree'=>$tree,'package_sha256'=>$hash,'file_recovery_id'=>$rid];
  $base=['format'=>'sokna-public-routine-update-state-v2','schema_version'=>2,'managed_tree_policy'=>'sokna-public-runtime-excluded-v1','active_version'=>$target,'previous_version'=>$source,'active_managed_tree_sha256'=>$tree,'active_product_tree_sha256'=>$tree,'lkg_recovery_id'=>$rid,'pending_verification'=>null,'activation_journal'=>null,'staged'=>null,'db_forward_fence'=>null,'history'=>[]];
  $pending=$base+['lab_db_backup_unlock_tx'=>$tx,'lab_db_backup_unlock'=>['context'=>$ctx,'strict_multibaseline_v1'=>true,'external_readback_required'=>false]];
  $path=$sd.'/state.json';$marker=$sd.'/activation.lock';$save=fn(array $s)=>file_put_contents($path,json_encode($s,JSON_THROW_ON_ERROR));$save($pending);file_put_contents($marker,json_encode(['format'=>'sokna-public-update-lock-v2','transaction_id'=>$tx,'version'=>$target]));$before=hash_file('sha256',$path);
  $status=fn()=>['routine_update'=>$o->snapshot(),'protocols'=>['routine_delta_v2'=>true]];
  $id=['transaction_id'=>$tx,'version'=>$target,'tree'=>$tree,'package_sha256'=>$hash];
  $s=$status();ck($s['routine_update']['maintenance_release_resume']===$id+['strict_multibaseline_v1'=>true],'real Public descriptor preserves transaction and protocol');
  ck(Local::pendingResumeIdentity($s)===$id,'real Local accepts exact postcommit identity');
  ck(hash_file('sha256',$path)===$before&&is_file($marker),'read-only status leaves marker and ledger intact');
  $bad=$id;$bad['transaction_id']='20261203-120000-1111111111';error(fn()=>$o->commitActivation('fixture',null,true,$bad),'public_resume_identity_mismatch');
  error(fn()=>$o->commitActivation('fixture',null,false,$id),'public_resume_identity_mismatch');
  ck(hash_file('sha256',$path)===$before&&is_file($marker),'server rejects stale identity and wrong transport before mutation');
  $bad=$s;$bad['routine_update']['maintenance_release_resume']['tree']=str_repeat('a',64);ck(Local::pendingResumeIdentity($bad)===null,'Local rejects differing target tree');
  $bad=$s;$bad['routine_update']['staged']=[];ck(Local::pendingResumeIdentity($bad)===null,'Local rejects ambiguous mixed phase');
  $bad=$s;unset($bad['routine_update']['db_forward_fence']);ck(Local::pendingResumeIdentity($bad)===null,'Local rejects missing state field');
  $bad=$pending;unset($bad['lab_db_backup_unlock']);$save($bad);$x=$status();ck($x['routine_update']['maintenance_release_pending']===true&&$x['routine_update']['maintenance_release_resume']===null&&Local::pendingResumeIdentity($x)===null,'malformed final release is visible but cannot continue');
  $save($pending);unlink($marker);ck(Local::pendingResumeIdentity($status())===$id,'continuation after marker removal still recognized');
  file_put_contents($stage.'/package.zip','changed fixture bytes');ck($status()['routine_update']['maintenance_release_resume']===null,'changed stage is not eligible');file_put_contents($stage.'/package.zip',$raw);
  $ordinary=$base;$ordinary['active_version']=$source;$ordinary['active_product_tree_sha256']=$ctx['source_tree'];$ordinary['pending_verification']=['transaction_id'=>$tx,'version'=>$target,'previous_version'=>$source,'recovery_id'=>$rid,'target_tree_sha256'=>$tree,'strict_multibaseline_v1'=>true];$ordinary['activation_journal']=$ordinary['pending_verification']+['phase'=>'pending_external_verification'];$ordinary['staged']=['version'=>$target,'base_version'=>$source,'base_tree_sha256'=>$ctx['source_tree'],'target_tree_sha256'=>$tree,'package_sha256'=>$hash,'strict_multibaseline_v1'=>true];$save($ordinary);$normal=$status();ck(Local::pendingResumeIdentity($normal)===$id,'ordinary precommit identity unchanged');
  error(fn()=>$o->commitActivation('fixture',null,true,$id),'public_resume_identity_mismatch');
  $save($base);$completed=$status();ck(Local::pendingResumeIdentity($completed)===null&&$completed['routine_update']['managed_tree_matches_expected']===true,'completed transaction is not eligible again');
  error(fn()=>$o->commitActivation('fixture',null,true,$id),'public_resume_identity_mismatch');
  $save($pending);
  $health=['ok'=>true,'component'=>'public-edge','database'=>'ready','version'=>$target,'update_protocol'=>2,'pending_migrations'=>0,'catalog_migrations'=>13,'applied_migrations'=>13,'routine_update'=>['active_version'=>$target,'pending_version'=>$target,'pending_verification'=>true,'maintenance_release_pending'=>true]];
  $done=$health;$done['routine_update']=['active_version'=>$target,'pending_version'=>'','pending_verification'=>false,'maintenance_release_pending'=>false];
  function localClient(array $states,array $healths):array {
   $c=new Client();$c->statusQueue=$states;$c->healthQueue=$healths;$ref=new \ReflectionClass(Local::class);$l=$ref->newInstanceWithoutConstructor();$ref->getProperty('client')->setValue($l,$c);$ref->getProperty('obs')->setValue($l,new Observability());return [$l,$c];
  }
  [$l,$c]=localClient([$s,$completed],[$health,$done]);$r=$l->activateUpdate($id);ck($r['maintenance_release_completed']===true,'explicit Local continuation returns confirmed completion');ck($c->calls===[['/api/v1/local/update/status',[]],['health',[]],['/api/v1/local/update/v3/commit',['maintenance_release_resume'=>$id]],['health',[]],['/api/v1/local/update/status',[]]],'only one exact v3 commit, no upload activation rollback');
  $v2=$s;$v2['routine_update']['maintenance_release_resume']['strict_multibaseline_v1']=false;[$l,$c]=localClient([$v2,$completed],[$health,$done]);$l->activateUpdate($id);ck($c->calls[2]===['/api/v1/local/update/v2/commit',['maintenance_release_resume'=>$id]],'v2 retains its original transport');
  [$l,$c]=localClient([$s],[]);error(fn()=>$l->activateUpdate(),'public_resume_identity_mismatch');ck(count($c->calls)===1,'no implicit continuation without explicit identity');
  $wrong=$id;$wrong['package_sha256']=str_repeat('a',64);[$l,$c]=localClient([$s],[]);error(fn()=>$l->activateUpdate($wrong),'public_resume_identity_mismatch');ck(count($c->calls)===1,'stale client identity sends no commit');
  $badHealth=$health;$badHealth['pending_migrations']=1;[$l,$c]=localClient([$s],[$badHealth]);error(fn()=>$l->activateUpdate($id),'public_postcommit_resume_unverified');ck(count($c->calls)===2,'unready schema sends no commit');
  [$l,$c]=localClient([$s],[$health]);$c->failCommit=true;error(fn()=>$l->activateUpdate($id),'fixture_transport_failed');ck(count($c->calls)===3,'lost commit response never triggers activation or rollback');
  [$l,$c]=localClient([$s,$completed],[$health,$health]);error(fn()=>$l->activateUpdate($id),'public_post_commit_schema_mismatch');ck(count($c->calls)===5,'pending health is not success even if status changed');
  [$l,$c]=localClient([$s,$s],[$health,$done]);error(fn()=>$l->activateUpdate($id),'public_post_commit_schema_mismatch');
  [$l,$c]=localClient([$s],[]);error(fn()=>$l->rollbackUpdate(),'public_lifecycle_in_progress');ck(count($c->calls)===1,'rollback refused before request');
  [$l,$c]=localClient([$s],[]);error(fn()=>$l->repairUpdate(),'public_lifecycle_in_progress');ck(count($c->calls)===1,'repair refused before request');
  file_put_contents($dir.'/probe.json',json_encode(['postcommit'=>['status'=>'fresh']+$s,'ordinary'=>['status'=>'fresh']+$normal,'completed'=>['status'=>'fresh']+$completed,'identity'=>$id]));copy($dir.'/probe.json',__DIR__.'/probe-fixture.json');
  echo "PASS LOCAL_POSTCOMMIT_TRANSPORT_DOUBLES_ONLY\n";
 } finally {clean($dir);}
}
