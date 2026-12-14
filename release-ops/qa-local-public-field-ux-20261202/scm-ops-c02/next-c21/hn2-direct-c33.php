<?php
declare(strict_types=1);
// Exact disposable HL -> HN2 official migration, not a second HM transition.
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES'||getenv('RUNNER_ENVIRONMENT')!=='github-hosted'||getenv('QA_DB_PASSWORD')!=='synthetic-cp116-ci-only')exit(2);
$w=realpath($argv[1]);if($w!==realpath(getenv('RUNNER_TEMP').'/next-c21'))exit(2);
$out=$argv[2];$root=$w.'/HK';$base=$w.'/base/HK';
$pdo=new PDO('mysql:host=127.0.0.1;port=3306;dbname=sokna_c21_notification;charset=utf8mb4','root',getenv('QA_DB_PASSWORD'),[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION,PDO::ATTR_TIMEOUT=>3]);
$checks=[];function ck($v,$n){global $checks;if(!$v)throw new RuntimeException($n);$checks[]=$n;echo "PASS $n\n";}
if(!copy(dirname($base).'/config.php',dirname($root).'/config.php'))throw new RuntimeException('fixture config');
require $root.'/bootstrap.php';
$m=new \Sokna\Local\Core\Migrations($pdo,$root.'/database/migrations');$history=$m->appliedVersions();
ck(count($history)===95&&str_starts_with(end($history),'0095_'),'actual_HL_095_origin');
foreach(glob($base.'/database/migrations/*.sql') as $f)ck(hash_file('sha256',$f)===hash_file('sha256',$root.'/database/migrations/'.basename($f)),'unchanged_'.basename($f));
// The fixture admin and all prior account fields must remain identical.
$users=$pdo->query('SELECT * FROM users ORDER BY id')->fetchAll(PDO::FETCH_ASSOC);
ck(count($users)>0,'existing_accounts_present');
$before=hash('sha256',serialize($users));
$added=['0096_notification_endpoint_generation','0097_notification_legacy_registration_generation'];
ck($m->migrate()===$added,'direct_HL_to_HN2_official_migration');
ck($m->appliedVersions()===array_merge($history,$added),'ledger_preserved');
ck($m->migrate()===[],'idempotent_migration');
ck(hash('sha256',serialize($pdo->query('SELECT * FROM users ORDER BY id')->fetchAll(PDO::FETCH_ASSOC)))===$before,'accounts_byte_preserved');
$svc=new \Sokna\Local\Domain\Notifications\NotificationService($pdo,\Sokna\Local\Core\Config::fromArray(['public'=>['base_url'=>'https://qa.invalid/cafe']]));
$uid=(int)$users[0]['id'];
$pdo->prepare('INSERT INTO notification_preferences(user_id,in_app_enabled,push_enabled,push_operations_enabled,push_management_enabled) VALUES(?,1,0,0,0) ON DUPLICATE KEY UPDATE in_app_enabled=1,push_enabled=0,push_operations_enabled=0')->execute([$uid]);
$svc->queueForUser($uid,'c33-direct-hn2','fixture','fixture','/',[],50,300);
$svc->processPending(10,(int)floor(microtime(true)*1000)+8000);
ck((int)$pdo->query("SELECT COUNT(*) FROM notification_inbox i JOIN notification_outbox o ON o.id=i.outbox_id WHERE o.event_key='c33-direct-hn2'")->fetchColumn()===1,'new_sender_in_app_after_direct_migration');
file_put_contents($out.'/c33-direct-migration-receipt.json',json_encode(['status'=>'PASS_EXACT_HL_HN2_DIRECT_MIGRATION_SCOPE','source_commit'=>getenv('GITHUB_SHA'),'checks'=>$checks,'old_sender_quiescence'=>'NOT_RUN','real_web_push'=>'NOT_RUN','native_panel'=>'NOT_RUN','production_authorized'=>false],JSON_PRETTY_PRINT|JSON_THROW_ON_ERROR));
