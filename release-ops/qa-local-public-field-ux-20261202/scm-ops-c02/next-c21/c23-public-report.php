<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES'||getenv('RUNNER_ENVIRONMENT')!=='github-hosted'||getenv('QA_DB_PASSWORD')!=='synthetic-cp116-ci-only')exit(2);
$w=realpath($argv[1]);$out=$argv[3];if($w!==realpath(getenv('RUNNER_TEMP').'/next-c21')||!is_file($w.'/.disposable-gate'))exit(2);
$root=$w.'/HK';$cfg=require $w.'/config.php';
require $root.'/bootstrap.php';
$pdo=new PDO('mysql:host=127.0.0.1;port=3306;dbname=sokna_c21_notification;charset=utf8mb4','root',getenv('QA_DB_PASSWORD'),[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
if($argv[2]==='prepare'){
 $m=new \Sokna\Local\Core\Migrations($pdo,$root.'/database/migrations');$m->migrate();
 $cfg['public']=['base_url'=>'http://127.0.0.1:18766','shared_secret'=>bin2hex(random_bytes(32))];
 $cfg['lan_staff']=['enabled'=>true,'base_url'=>'https://127.0.0.1:18767','allowed_origin'=>'http://127.0.0.1:18766','mode'=>'lan_preferred_public_fallback','config_version'=>2];
 file_put_contents($w.'/config.php','<?php return '.var_export($cfg,true).';');
 $users=$pdo->query("SELECT id,username,password_hash FROM users WHERE username IN('c21-fixture-admin','c22-report-reader') ORDER BY id")->fetchAll(PDO::FETCH_ASSOC);
 if(count($users)!==2)throw new RuntimeException('fixture actors missing');
 foreach($users as $u){
  $pdo->prepare("INSERT INTO remote_user_credentials(user_id,password_hash,source_mode) VALUES(?,?,'local_password') ON DUPLICATE KEY UPDATE password_hash=VALUES(password_hash),source_mode='local_password'")->execute([$u['id'],$u['password_hash']]);
  if($u['username']==='c22-report-reader')$pdo->prepare("INSERT INTO user_capabilities(user_id,capability,enabled) VALUES(?,'remote_access',1) ON DUPLICATE KEY UPDATE enabled=1")->execute([$u['id']]);
 }
 file_put_contents($out.'/public-fixture-actors.json',json_encode(array_map(fn($u)=>['id'=>(int)$u['id'],'username'=>$u['username']],$users),JSON_THROW_ON_ERROR));exit;
}
if($argv[2]!=='sync')exit(2);
$core=sokna_local_bootstrap($cfg);
$publisher=$core->publicEdgePublisher();$client=$core->publicEdgeSyncClient();
$r=$publisher->syncAutomaticProjection(5);
if(!($r['channels']['auth']['ok']??false)||!($r['channels']['installation']['ok']??false))throw new RuntimeException('signed auth or installation projection failed');
$models=$core->publicProjectionBuilder()->remoteModelsFor(['reports','operations_workspace','inventory','inventory_cost']);
if(count($models)!==4)throw new RuntimeException('projection missing');
$reports=array_values(array_filter($models,fn($m)=>$m['model_key']==='reports'))[0]['payload'];
$rows=$reports['inventory']['purchase_price_changes']['rows']??[];
if(count($rows)!==3)throw new RuntimeException('actual purchase projection row count '.count($rows));
$result=$client->postRaw('/api/v1/local/read-models',['models'=>$models],5);
if(($result['status']??0)!==200||($result['body']['ok']??false)!==true||((int)($result['body']['synced']??0)+(int)($result['body']['unchanged']??0))!==4)throw new RuntimeException('signed report sync failed');
$publisher->syncHeartbeat(5);
file_put_contents($out.'/public-signed-report.json',json_encode(['range'=>$reports['range'],'rows'=>$rows,'signed_models'=>4],JSON_THROW_ON_ERROR));
echo "PASS actual signed Local purchase report projection\n";
