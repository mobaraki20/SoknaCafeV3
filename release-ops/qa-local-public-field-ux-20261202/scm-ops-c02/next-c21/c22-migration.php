<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES'||getenv('RUNNER_ENVIRONMENT')!=='github-hosted'||getenv('QA_DB_PASSWORD')!=='synthetic-cp116-ci-only')exit(2);
$root=realpath($argv[1]);$base=realpath($argv[2]);$out=$argv[3];
if(!$root||!$base||basename($root)!=='HK'||basename($base)!=='HK'||!str_starts_with($root,getenv('RUNNER_TEMP').DIRECTORY_SEPARATOR))exit(2);
$pdo=new PDO('mysql:host=127.0.0.1;port=3306;dbname=sokna_c21_notification;charset=utf8mb4','root',getenv('QA_DB_PASSWORD'),[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
// Use the SAME already-installed synthetic config and media vault, as a
// Maintenance sibling-slot migration would. No weakening of photo preflight.
if(!is_file(dirname($base).'/config.php')||file_exists(dirname($root).'/config.php'))throw new RuntimeException('fixture config mismatch');
if(!copy(dirname($base).'/config.php',dirname($root).'/config.php'))throw new RuntimeException('fixture config copy failed');
require $root.'/bootstrap.php';
$checks=[];function ck($ok,$label){global $checks;if(!$ok)throw new RuntimeException($label);$checks[]=$label;echo "PASS $label\n";}
$m=new \Sokna\Local\Core\Migrations($pdo,$root.'/database/migrations');
$v='0096_notification_endpoint_generation';
$history=$m->appliedVersions();
ck(str_starts_with(end($history),'0095_')&&!in_array($v,$history,true),'exact historical 0095 ledger');
foreach(glob($base.'/database/migrations/*.sql') as $f)ck(hash_file('sha256',$f)===hash_file('sha256',$root.'/database/migrations/'.basename($f)),'historical SQL '.basename($f));
$ledger=$pdo->query("SELECT * FROM schema_migration_statements ORDER BY version,ordinal_no")->fetchAll(PDO::FETCH_ASSOC);
$uid=(int)$pdo->query('SELECT id FROM users WHERE active=1 ORDER BY id LIMIT 1')->fetchColumn();
$endpoint='https://push.invalid/c22-migration';$h=hash('sha256',$endpoint);
$pdo->prepare('INSERT INTO notification_push_endpoint_owners(endpoint_hash,user_id,endpoint_url,last_seen_at) VALUES(?,?,?,UTC_TIMESTAMP())')->execute([$h,$uid,$endpoint]);
$before=$pdo->query('SELECT * FROM users ORDER BY id')->fetchAll(PDO::FETCH_ASSOC);
ck($m->migrate($v)===[],'stop before 0096 leaves database unchanged');
// Force failure at the durable ledger update AFTER the real ALTER has committed.
// No product fault hook or historical migration edit.
$pdo->exec("CREATE TRIGGER c22_interrupt_0096 BEFORE UPDATE ON schema_migration_statements FOR EACH ROW BEGIN IF NEW.version='0096_notification_endpoint_generation' AND NEW.ordinal_no=1 AND NEW.state='applied' THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='C22_POST_DDL_INTERRUPT'; END IF; END");
try{$m->migrate();throw new LogicException('interrupt not observed');}catch(PDOException $e){ck(str_contains($e->getMessage(),'C22_POST_DDL_INTERRUPT'),'real post-DDL ledger failure');}
finally{$pdo->exec('DROP TRIGGER c22_interrupt_0096');}
ck(!in_array($v,$m->appliedVersions(),true),'migration not falsely completed');
ck((int)$pdo->query("SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='notification_push_endpoint_owners' AND COLUMN_NAME='generation'")->fetchColumn()===1,'DDL committed before interruption');
ck($pdo->query("SELECT state FROM schema_migration_statements WHERE version='$v' AND ordinal_no=1")->fetchColumn()==='running','durable running statement retained');
ck($m->migrate()===[$v],'official engine resumes exact 0096');
$generation=$pdo->query("SELECT generation FROM notification_push_endpoint_owners WHERE endpoint_hash='$h'")->fetchColumn();
ck(is_string($generation)&&preg_match('/^[a-f0-9]{32}$/D',$generation)===1,'historical endpoint generation populated');
ck($m->appliedVersions()===array_merge($history,[$v]),'historical version ledger preserved');
ck($pdo->query("SELECT * FROM schema_migration_statements WHERE version<>'$v' ORDER BY version,ordinal_no")->fetchAll(PDO::FETCH_ASSOC)===$ledger,'historical statement ledger preserved');
ck($pdo->query('SELECT * FROM users ORDER BY id')->fetchAll(PDO::FETCH_ASSOC)===$before,'historical user rows preserved');
ck((int)$pdo->query("SELECT COUNT(*) FROM schema_migration_statements WHERE version='$v' AND state='applied'")->fetchColumn()===2,'both 0096 statements applied');
ck($m->migrate()===[]&&$pdo->query("SELECT generation FROM notification_push_endpoint_owners WHERE endpoint_hash='$h'")->fetchColumn()===$generation,'repeat idempotent and generation preserved');
$old='https://push.invalid/c22-legacy-writer';$pdo->prepare('INSERT INTO notification_push_endpoint_owners(endpoint_hash,user_id,endpoint_url,last_seen_at) VALUES(?,?,?,UTC_TIMESTAMP())')->execute([hash('sha256',$old),$uid,$old]);
ck((int)$pdo->query('SELECT COUNT(*) FROM notification_push_endpoint_owners WHERE generation IS NULL')->fetchColumn()===1,'predecessor insert schema compatibility');
file_put_contents($out.'/migration-receipt.json',json_encode(['scope'=>'OFFICIAL_LOCAL_0095_0096_ENGINE_POST_DDL_FAILURE_RESUME','checks'=>$checks,'historical_versions'=>count($history),'migration'=>$v,'backup_restore'=>'NOT_RUN','mixed_application_runtime'=>'NOT_RUN','production_authorized'=>false],JSON_PRETTY_PRINT|JSON_THROW_ON_ERROR));
