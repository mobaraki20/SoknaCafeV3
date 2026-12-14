<?php
declare(strict_types=1);
// Run only after the existing empty-root clean install on a disposable runner.
if(PHP_SAPI!=='cli'||getenv('RUNNER_ENVIRONMENT')!=='github-hosted'||getenv('SOKNA_QA_DISPOSABLE')!=='YES')exit(2);
$r=realpath(getenv('RUNNER_TEMP'));$root=realpath($r.'/empty-public');
if($root!==$r.'/empty-public'||!is_file($root.'/install.lock'))exit(3);
$cfg=require $root.'/config.php';
if(($cfg['db']['host']??null)!=='127.0.0.1'||($cfg['db']['name']??null)!=='sokna_clean_disposable_qa'||($cfg['app']['storage_dir']??null)!==$r.'/private-public')exit(4);
require $root.'/bootstrap.php';
$core=sokna_public_bootstrap($cfg);$pdo=$core->database();$kernel=new \Sokna\PublicEdge\Http\PublicHttpKernel($core,$root);
$install='fixture-clean-exact-qa';$a='qa-c43-a';$b='qa-c43-b';$c='qa-c43-read-only';
$checks=[];$out=$r.'/c43-api-receipt.json';
function ck(bool $v,string $name):void{global $checks,$out;$checks[$name]=$v;file_put_contents($out,json_encode(['status'=>'INCOMPLETE','checks'=>$checks,'scope'=>'actual kernel/adapters/MariaDB; Local ACK is synthetic'],JSON_PRETTY_PRINT|JSON_THROW_ON_ERROR));if(!$v)throw new RuntimeException($name);}
ck(str_contains((string)$pdo->query('SELECT VERSION()')->fetchColumn(),'MariaDB'),'actual_MariaDB');
ck((string)$pdo->query('SELECT installation_id FROM installations')->fetchColumn()===$install,'isolated_paired_fixture');
$rows=[];foreach([$a,$b,$c] as $i=>$id)$rows[]=['projection_id'=>$id,'username'=>$id,'display_name'=>'Disposable QA','role'=>$i===1?'admin':'operator','password_hash'=>password_hash(bin2hex(random_bytes(16)),PASSWORD_DEFAULT),'capabilities'=>$i===1?['*']:($i===0?['notifications.push','notifications.read']:['notifications.read']),'active'=>true];
ck($core->authProjections()->sync($install,$rows)===3,'actual_auth_projections_fixture');
$core->connectivity()->heartbeat($install,'3.0.0-qa','observed_recently');
$ta=$core->publicSessions()->issue($install,$a)['token'];$tb=$core->publicSessions()->issue($install,$b)['token'];$tc=$core->publicSessions()->issue($install,$c)['token'];
function req(string $token,string $method,string $path,array $q=[],?array $payload=null):array{global $kernel;$v=$kernel->handle($method,$path,$q,$payload===null?'':json_encode($payload,JSON_THROW_ON_ERROR),['Cookie'=>'sokna_staff='.rawurlencode($token),'Accept'=>'application/json','Content-Type'=>'application/json']);return [$v['status'],json_decode($v['body'],true,32,JSON_THROW_ON_ERROR)];}
function envelope(string $id,string $kind,array $payload,string $actor,int $expires=120):array{global $install;return ['request_id'=>$id,'kind'=>$kind,'created_at'=>gmdate('c',time()-5),'expires_at'=>gmdate('c',time()+$expires),'payload'=>$payload,'expected_installation_id'=>$install,'expected_projection_id'=>$actor];}
function query(string $id,string $actor):array{global $install;return ['request_id'=>$id,'expected_installation_id'=>$install,'expected_projection_id'=>$actor];}
function id():string{return 'push-'.bin2hex(random_bytes(16));}
function post($token,$env):array{return req($token,'POST','/api/staff/realtime',[],$env);}
function result($token,$q):array{return req($token,'GET','/api/staff/realtime/result',$q);}
function countId(string $id):int{global $pdo,$install;$q=$pdo->prepare('SELECT COUNT(*) FROM realtime_requests WHERE installation_id=? AND request_id=?');$q->execute([$install,$id]);return (int)$q->fetchColumn();}
$endpoint='https://push.example.invalid/c43-fixture';$hash=hash('sha256',$endpoint);$payload=['subscription'=>['endpoint'=>$endpoint,'keys'=>['p256dh'=>'synthetic-not-real','auth'=>'synthetic-not-real']]];
$e=envelope(id(),'notification.push.subscribe',$payload,$a);$i=$e['request_id'];
[$status,$j]=post($tb,$e);ck($status===409&&$j['error']==='device_session_changed'&&countId($i)===0,'stale_admin_cookie_cannot_post_for_original_actor');
[$status,$j]=post($ta,array_replace($e,['expected_installation_id'=>'other-installation']));ck($status===409&&countId($i)===0,'wrong_installation_rejected');
$x=$e;unset($x['expected_projection_id']);[$status,$j]=post($ta,$x);ck($status===409&&countId($i)===0,'partial_owner_expectation_rejected');
[$status,$j]=post($ta,array_replace($e,['expected_projection_id'=>[$a]]));ck($status===409&&countId($i)===0,'malformed_owner_expectation_rejected');
[$status,$j]=post('',$e);ck($status===401&&countId($i)===0,'unauthenticated_POST_rejected');
[$status,$j]=result($ta,query($i,$a));ck($status===404&&$j['error']==='not_found','initial_absent_status');
[$status,$j]=post($ta,$e);ck($status===202&&$j['state']==='queued'&&countId($i)===1,'original_request_enqueued_once');
[$status,$j]=post($ta,$e);ck($status===200&&$j['deduplicated']===true&&countId($i)===1,'exact_same_ID_replay_deduplicated');
[$status,$j]=post($ta,array_replace($e,['expires_at'=>gmdate('c',time()+600)]));ck($status===409&&$j['error']==='request_id_conflict'&&countId($i)===1,'same_ID_changed_envelope_rejected');
[$status,$j]=result($tb,query($i,$a));ck($status===409&&$j['error']==='device_session_changed','stale_admin_cookie_cannot_reconcile_original_actor');
[$status,$j]=result($tc,['request_id'=>$i]);ck($status===403&&$j['error']==='forbidden','existing_result_owner_gate_preserved');
[$status,$j]=result($ta,query($i,$a));ck($status===200&&$j['request_id']===$i&&$j['state']==='queued'&&$j['terminal']===false,'same_request_actual_queued_receipt');
$claim=$core->realtime()->claim($install);ck($claim['status']===200&&$claim['body']['request']['request_id']===$i&&$claim['body']['request']['actor_projection_id']===$a&&!isset($claim['body']['request']['expected_projection_id']),'original_actor_and_payload_forwarded_without_optional_expectations');
[$status,$j]=result($ta,query($i,$a));ck($status===200&&$j['state']==='claimed'&&$j['terminal']===false,'actual_claimed_receipt');
// Synthetic Local terminal ACK through the unchanged relay service, not a real device registration.
$ack=['request_id'=>$i,'lease_token'=>$claim['body']['lease_token'],'state'=>'committed','result'=>['success'=>true,'affected_model_requirements'=>[['model_key'=>'notifications','min_sequence'=>1]]]];
ck($core->realtime()->ack($install,$ack)['status']===200,'synthetic_Local_ACK_actual_queue_transition');
[$status,$j]=result($ta,query($i,$a));ck($status===200&&$j['state']==='committed'&&$j['terminal']===true&&$j['visibility']['visible']===false,'committed_receipt_does_not_imply_projection_visible');
$model=['items'=>[],'push'=>['binding_ready'=>true,'bridge_configured'=>true,'vapid_public_key'=>'fixture','subscriptions'=>[['projection_id'=>$a,'endpoint_hash'=>$hash],['projection_id'=>$b,'endpoint_hash'=>hash('sha256','foreign-fixture')]],'preferences'=>[]]];
$sync=$core->remoteReadModels()->sync($install,['models'=>[['format'=>'sokna-remote-read-v1','model_key'=>'notifications','source_version'=>\Sokna\PublicEdge\Core\CanonicalJson::sha256($model),'generated_at'=>gmdate('c'),'payload'=>$model]]]);ck($sync['status']===200&&$sync['body']['synced']===1,'synthetic_projection_through_actual_product_service');
[$status,$j]=req($ta,'GET','/api/staff/read',['model'=>'notifications','expected_installation_id'=>$install,'expected_projection_id'=>$a]);ck($status===200&&count($j['payload']['push']['subscriptions'])===1&&$j['payload']['push']['subscriptions'][0]['endpoint_hash']===$hash,'actual_read_model_filters_to_current_account');
[$status,$j]=req($tb,'GET','/api/staff/read',['model'=>'notifications','expected_installation_id'=>$install,'expected_projection_id'=>$a]);ck($status===409&&$j['error']==='device_session_changed','stale_admin_cookie_cannot_read_projection_for_previous_intent');
[$status,$j]=req($tb,'GET','/api/staff/read',['model'=>'notifications']);ck($status===200&&count($j['payload']['push']['subscriptions'])===1&&$j['payload']['push']['subscriptions'][0]['endpoint_hash']!==$hash,'legacy_read_contract_and_account_filter_preserved');
$e2=envelope(id(),'notification.push.unsubscribe',['endpoint'=>$endpoint],$a,-1);[$status,$j]=post($ta,$e2);ck($status===202,'expired_same_ID_envelope_accepted_as_queue_record');
[$status,$j]=result($ta,query($e2['request_id'],$a));ck($status===200&&$j['state']==='expired'&&$j['error_code']==='command_expired_before_claim','actual_expired_before_claim_settled');
$e3=envelope(id(),'notification.push.unsubscribe',['endpoint'=>$endpoint],$c);[$status,$j]=post($tc,$e3);ck($status===403&&countId($e3['request_id'])===0,'existing_push_capability_gate_preserved');
$legacy=envelope(id(),'notification.push.unsubscribe',['endpoint'=>$endpoint],$a);unset($legacy['expected_installation_id'],$legacy['expected_projection_id']);[$status,$j]=post($ta,$legacy);ck($status===202&&countId($legacy['request_id'])===1,'legacy_POST_contract_preserved');
[$status,$j]=post($ta,$e);ck($status===200&&$j['state']==='committed'&&countId($i)===1,'replay_after_commit_returns_original_receipt');
$core->publicSessions()->revoke($ta);[$status,$j]=result($ta,query($i,$a));ck($status===401,'revoked_session_cannot_reconcile');
$ta=$core->publicSessions()->issue($install,$a)['token'];[$status,$j]=result($ta,query($i,$a));ck($status===200&&$j['request_id']===$i&&$j['state']==='committed','new_session_same_actor_reconciles_old_ID');
ck(countId($i)===1,'one_database_row_for_original_request');
file_put_contents($out,json_encode(['status'=>'PASS_C43_REAL_PUBLIC_KERNEL_DB_RECONCILIATION_SCOPE','source_commit'=>getenv('GITHUB_SHA'),'checks'=>$checks,'php_version'=>PHP_VERSION,'database'=>'MariaDB 11.4 disposable','real_local_execution'=>false,'real_push'=>false,'production_authorized'=>false],JSON_PRETTY_PRINT|JSON_THROW_ON_ERROR));
echo 'PASS actual Public kernel and MariaDB reconciliation contract '.count($checks)." checks\n";
