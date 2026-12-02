<?php
declare(strict_types=1);
// Disposable GitHub Actions only. No production URLs, credentials or data accepted.
if(getenv('GITHUB_ACTIONS')!=='true'||getenv('SOKNA_MOVE_QA_ONLY')!=='YES')throw new RuntimeException('DISPOSABLE_ONLY');
$root='/var/www/sokna-move-lab';$local=$root.'/local/web';$id='qa-local-move-001';$data=$root.'/local/data';
$epoch=(int)getenv('QA_EPOCH');$same=getenv('QA_SAME')==='1';$up=getenv('QA_SOURCE_UP')==='1';$restore=getenv('QA_RESTORE')==='1';
if(!in_array($epoch,[1,2,7],true))throw new RuntimeException('fixture epoch');
$target='https://new.sokna.test:18443';$old='https://old.sokna.test:18443';$source=$same?$target:($up?$old:'https://gone.sokna.test:18444');
$pass='disposable-sokna-move-ci';$owner='disposable-owner-password-ci';$emergency='disposable-emergency-ci';$oldSecret=bin2hex(random_bytes(32));
function ck(bool $b,string $label):void{if(!$b)throw new RuntimeException($label);echo 'PASS '.$label.PHP_EOL;}
function db(string $name=''):PDO{if(!in_array($name,['','sokna_move_local','sokna_move_old','sokna_move_new'],true))throw new RuntimeException('fixture only');return new PDO('mysql:host=127.0.0.1;port=3306;charset=utf8mb4'.($name===''?'':';dbname='.$name),'root','disposable-sokna-move-ci',[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION,PDO::ATTR_DEFAULT_FETCH_MODE=>PDO::FETCH_ASSOC]);}
function http(string $origin,string $path,?array $body=null,?string $cookie=null):array{
 $c=curl_init($origin.$path);$headers=['Accept: application/json'];if($body!==null){$headers[]='Content-Type: application/json';$headers[]='Origin: '.$origin;$headers[]='Sec-Fetch-Site: same-origin';curl_setopt($c,CURLOPT_POST,true);curl_setopt($c,CURLOPT_POSTFIELDS,json_encode($body,JSON_THROW_ON_ERROR));}
 curl_setopt_array($c,[CURLOPT_RETURNTRANSFER=>true,CURLOPT_CONNECTTIMEOUT=>5,CURLOPT_TIMEOUT=>90,CURLOPT_HTTPHEADER=>$headers,CURLOPT_FOLLOWLOCATION=>false,CURLOPT_COOKIEFILE=>$cookie??'',CURLOPT_COOKIEJAR=>$cookie??'',CURLOPT_NOPROXY=>'*']);$raw=curl_exec($c);$status=(int)curl_getinfo($c,CURLINFO_RESPONSE_CODE);curl_close($c);$json=is_string($raw)?json_decode($raw,true):null;return ['status'=>$status,'body'=>is_array($json)?$json:[],'html'=>is_string($raw)?$raw:''];
}
function installPublic(string $url,string $schema,string $cookie):array{global $pass,$owner,$emergency;
 $s=http($url,'/setup/api.php?action=status',null,$cookie);ck($s['status']===200&&!$s['body']['setup']['installed']&&$s['body']['preflight']['ok'],'fresh Public setup preflight '.$schema);
 $b=['csrf'=>$s['body']['csrf'],'db'=>['host'=>'127.0.0.1','port'=>'3306','name'=>$schema,'user'=>'root','pass'=>$pass],'create_database'=>true,'routing_probe_ok'=>true,'owner_password'=>$owner,'emergency_password'=>$emergency,'storage_dir'=>'storage'];
 $r=http($url,'/setup/api.php?action=install',$b,$cookie);ck($r['status']===200&&($r['body']['installed']??false)===true&&!$r['body']['paired'],'actual Public install '.$schema.' status '.$r['status'].' code '.($r['body']['code']??''));return $r['body'];
}
require $local.'/bootstrap.php';
use Sokna\Local\Core\Bootstrap;use Sokna\Local\Core\Config;use Sokna\Local\Domain\PublicEdge\PublicEdgeSyncClient;use Sokna\Local\Domain\PublicEdge\PublicMoveApprovalLedger;use Sokna\Local\Domain\PublicEdge\PublicMoveLocalApprovalService;use Sokna\Local\Domain\PublicEdge\PublicMoveLocalFlow;use Sokna\Local\Domain\PublicEdge\PublicMoveSimpleReplacement;use Sokna\Local\Domain\PublicEdge\PublicMoveUiInspectionService;
$pdo=db('sokna_move_local');$config=require $root.'/local/config.php';$config['public']=['base_url'=>$source,'shared_secret'=>$oldSecret];
file_put_contents($root.'/local/config.php',"<?php return ".var_export($config,true).";\n",LOCK_EX);
$core=Bootstrap::fromArray($config);if($epoch>1){$core->publicAuthorityState()->markReenrolled($epoch);$core->publicAuthorityState()->markActive($epoch);}if($restore)$core->publicAuthorityState()->markRestoreRequired('qa_preexisting_restore');
$beforeItems=$pdo->query('SELECT id,price,discount_reference_price FROM items ORDER BY id')->fetchAll();$beforeTables=$pdo->query('SELECT id,code,access_token FROM cafe_tables ORDER BY id')->fetchAll();$beforeOrders=$pdo->query('SELECT COUNT(*) FROM orders')->fetchColumn();
ck(count($beforeItems)>=144&&count($beforeTables)>0&&$core->publicAuthorityState()->epoch()===$epoch,'Local seeded business and exact source epoch');
if($up){
 $o=installPublic($old,'sokna_move_old',$root.'/old-cookies');$p=http($old,'/setup/api.php?action=pair',['installation_id'=>$id,'pairing_code'=>$o['pairing_code'],'shared_secret'=>$oldSecret,'display_name'=>'QA old']);ck($p['status']===200&&$p['body']['paired'],'old original Public paired');
 $oldDb=db('sokna_move_old');$oldDb->prepare('UPDATE installations SET authority_epoch=?,authority_epoch_required=1 WHERE installation_id=?')->execute([$epoch,$id]); // historical fixture generation only
 $oldDb->prepare("INSERT INTO realtime_requests(installation_id,authority_epoch,request_id,request_hash,kind,actor_projection_id,envelope_json,state,expires_at) VALUES(?,?,?,?,'guest.order','qa-fixture','{}','queued',DATE_ADD(UTC_TIMESTAMP(),INTERVAL 30 MINUTE))")->execute([$id,$epoch,'qa-open-request',hash('sha256','qa-open-request')]);
 ck((int)$oldDb->query("SELECT COUNT(*) FROM realtime_requests WHERE state='queued'")->fetchColumn()===1,'old Public has a pending request');
}
$n=installPublic($target,'sokna_move_new',$root.'/new-cookies');$newDb=db('sokna_move_new');
$setup=$core->publicEdgeSyncClient()->destinationSetupStatus($target);ck(PublicMoveUiInspectionService::isFreshSetup($setup,$target)&&$setup['replacement_authority_protocol']===1,'fresh destination supports generation contract');
$inspection=new PublicMoveUiInspectionService($source,$core->publicAuthorityState()->phase(),fn()=>throw new RuntimeException('source rebind must not be used'),fn($u)=>$core->publicEdgeSyncClient()->deploymentTargetHealth($u,6),fn($u)=>$core->publicEdgeSyncClient()->destinationSetupStatus($u));$decision=$inspection->inspect($target);ck($decision['route']==='awaiting_owner','destination discovery independent of old source');
$ledger=new PublicMoveApprovalLedger($core->database());$session=bin2hex(random_bytes(32));$approval=new PublicMoveLocalApprovalService($ledger,fn($s)=>hash_equals($s,$session)?['authenticated'=>true,'role'=>'admin','installation_id'=>$id]:null,random_bytes(32),random_bytes(32));$flow=new PublicMoveLocalFlow($ledger,$approval,$id);
$begin=$flow->begin($target,$source,'',time(),null,$same);$challenge=$begin['challenge'];$op=$begin['operation_id'];
$cookie=$root.'/new-cookies';$login=http($target,'/api/v1/owner/login',['password'=>$owner],$cookie);ck($login['status']===200&&$login['body']['ok'],'actual destination owner login');
$prep=http($target,'/api/v1/owner/consent_prepare',['challenge'=>$challenge],$cookie);ck($prep['status']===200&&!empty($prep['body']['csrf']),'actual destination owner CSRF');
$consent=http($target,'/api/v1/owner/consent_sign',['challenge'=>$challenge,'csrf'=>$prep['body']['csrf']],$cookie);ck($consent['status']===200&&$consent['body']['move_kind']==='fresh_unpaired','actual signed destination owner receipt');
$proof=$consent['body'];$confirmed=$flow->confirm($op,$session,$proof['proof']['attestation'],$proof['receipt_envelope'],time());ck($confirmed['status']==='owner_approved','Local admin confirmation and durable ledger');
$move=new PublicMoveSimpleReplacement($core,$ledger,$id,$data);$started=$move->start($op,$proof['pairing_code'],1);ck($started['status']==='sync_pending','fresh pairing executed');
$row=$newDb->query('SELECT authority_epoch,authority_epoch_required,order_intake_enabled,public_move_intake_paused FROM installations')->fetch();ck((int)$row['authority_epoch']===$epoch+1&&(int)$row['authority_epoch_required']===1&&(int)$row['order_intake_enabled']===0&&(int)$row['public_move_intake_paused']===1,'destination generation advanced and intake closed');
ck($core->publicAuthorityState()->epoch()===$epoch&&((require $root.'/local/config.php')['public']['shared_secret'])===$oldSecret,'old Local binding remains until synchronization');
// Use real application finish with durable state and actual HTTPS transport. No direct writes to the move ledger or destination credentials.
for($i=0;$i<12;$i++){
 $freshConfig=require $root.'/local/config.php';$core=Bootstrap::fromArray($freshConfig);$ledger=new PublicMoveApprovalLedger($core->database());$move=new PublicMoveSimpleReplacement($core,$ledger,$id,$data);$done=$move->finish($op);echo 'Finish status '.($done['status']??'unknown').' remaining '.($done['media_remaining']??0).PHP_EOL;
 if($done['completed']??false)break;
 $row=$newDb->query('SELECT order_intake_enabled,public_move_intake_paused FROM installations')->fetch();ck((int)$row['order_intake_enabled']===0&&(int)$row['public_move_intake_paused']===1,'intake stays closed during retry');
 if(($done['auto_retry']??false)!==true)break;
}
ck(($done['completed']??false)===true,'real full synchronization and move activation');
$after=require $root.'/local/config.php';$core=Bootstrap::fromArray($after);ck($after['public']['base_url']===$target&&$after['public']['shared_secret']!==$oldSecret&&$core->publicAuthorityState()->epoch()===$epoch+1&&$core->publicAuthorityState()->phase()==='active','committed new config and monotonic authority');
$r=$newDb->query('SELECT authority_epoch,order_intake_enabled,public_move_intake_paused FROM installations')->fetch();ck((int)$r['authority_epoch']===$epoch+1&&(int)$r['order_intake_enabled']===1&&(int)$r['public_move_intake_paused']===0,'destination intake active after verified sync only');
ck($pdo->query('SELECT id,price,discount_reference_price FROM items ORDER BY id')->fetchAll()===$beforeItems&&$pdo->query('SELECT id,code,access_token FROM cafe_tables ORDER BY id')->fetchAll()===$beforeTables&&$pdo->query('SELECT COUNT(*) FROM orders')->fetchColumn()===$beforeOrders,'Local prices table QR identity and orders unchanged');
$revision=$core->publicProjectionBuilder()->guestPublish()['revision_id'];$actual=$newDb->query('SELECT revision_id FROM guest_active_revisions')->fetchColumn();ck($revision===$actual,'actual active guest catalog revision equals Local');
ck((int)$newDb->query('SELECT COUNT(*) FROM remote_read_models')->fetchColumn()>=11,'all read models present');
ck(http($target,'/menu')['status']===200,'real destination menu HTTP 200');
$stale=$after;$stale['public']['shared_secret']=$oldSecret;$staleClient=new PublicEdgeSyncClient(Config::fromArray($stale));$rejected=$staleClient->postRaw('/api/v1/local/authority/status',['authority_epoch'=>$epoch+1],5);ck($rejected['status']===401,'old credential rejected by new destination');
$wrong=new PublicEdgeSyncClient(Config::fromArray($after));$rejected=$wrong->postRaw('/api/v1/local/authority/status',['authority_epoch'=>$epoch],5);ck($rejected['status']===409&&($rejected['body']['error']??'')==='authority_epoch_mismatch','old generation rejected');
if($up){ck((int)$oldDb->query("SELECT COUNT(*) FROM realtime_requests WHERE request_id='qa-open-request'")->fetchColumn()===1,'source pending request not deleted');if(!$same)ck($done['source_retirement']==='fenced'&&(int)$oldDb->query('SELECT order_intake_enabled FROM installations')->fetchColumn()===0,'distinct reachable source fenced');else ck($done['source_retirement']==='manual_required','same URL source retirement is advisory');}else ck(in_array($done['source_retirement'],['unknown','manual_required'],true),'lost source cannot block cutover');
ck((new PublicMoveApprovalLedger($core->database()))->status($id,$op)['status']==='completed','operation ledger released');
echo json_encode(['status'=>'PASS','same_url'=>$same,'source_available'=>$up,'preexisting_restore_phase'=>$restore,'source_epoch'=>$epoch,'target_epoch'=>$epoch+1,'old_source_retirement'=>$done['source_retirement'],'full_sync'=>true,'menu_http_200'=>true,'old_key_rejected'=>true,'data_unchanged'=>true,'actual_production_host'=>false,'browser_controller_tested'=>false,'new_guest_order_delivery_tested'=>false],JSON_THROW_ON_ERROR).PHP_EOL;
