<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli'||getenv('GITHUB_ACTIONS')!=='true'||getenv('SOKNA_231HB_QA')!=='YES'||$argc!==2)throw new RuntimeException('DISPOSABLE_ONLY');
$root=$argv[1];require $root.'/web/bootstrap.php';require_once $root.'/web/src/Setup/BrowserSetupService.php';
$setup=new \Sokna\Local\Setup\BrowserSetupService($root,$root.'/web');
$pre=$setup->preflight($root.'/data');if(!$pre['ok'])throw new RuntimeException(json_encode($pre));
$setup->installNew(['db'=>['host'=>'127.0.0.1','port'=>'3306','name'=>'sokna_231hb_qa','user'=>'root','pass'=>'disposable-231hb-qa'],'create_database'=>true,'data_dir'=>$root.'/data','timezone'=>'Asia/Tehran','admin_user'=>'qa.admin','admin_password'=>'Disposable-231hb-only','cafe_name'=>'SOKNA disposable QA','table_count'=>3]);
if(!$setup->status()['installed'])throw new RuntimeException('INSTALL_FAILED');
function db(): PDO{return new PDO('mysql:host=127.0.0.1;port=3306;dbname=sokna_231hb_qa;charset=utf8mb4','root','disposable-231hb-qa',[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION,PDO::ATTR_EMULATE_PREPARES=>false]);}
function ck(bool $b,string $label): void{if(!$b)throw new RuntimeException($label);echo "PASS $label\n";}
$pdo=db();ck((int)$pdo->query('SELECT COUNT(*) FROM schema_migrations')->fetchColumn()===94,'all_94_migrations');
$pdo->prepare("INSERT INTO users(username,password_hash,display_name,role,active) VALUES(?,?,?,'admin',1)")->execute(['qa.other',password_hash('Disposable-231hb-other',PASSWORD_DEFAULT),'QA other']);
$otherId=(int)$pdo->lastInsertId();$id=(int)$pdo->query("SELECT id FROM users WHERE username='qa.admin'")->fetchColumn();
use Sokna\Local\Domain\Account\UserUiPreferenceService;
$u=new UserUiPreferenceService($pdo);$v=new UserUiPreferenceService(db());
ck($u->forUser($id)===[],'new_user_default');ck($u->savePatch($id,['theme'=>'dark','toast_routine_enabled'=>true])===['theme'=>'dark','toast_routine_enabled'=>true],'strict_boolean_save');ck($v->forUser($otherId)===[],'other_user_isolated');
$v->savePatch($id,['hall_sort'=>'number']);ck($u->forUser($id)['toast_routine_enabled']===true,'unrelated_patch_retains_toast');
$u->savePatch($id,['toast_routine_enabled'=>false]);$v->savePatch($id,['toast_routine_enabled'=>'true']);ck($v->forUser($id)['toast_routine_enabled']===false,'false_persists_invalid_rejected');
$pdo->beginTransaction();$u->savePatch($id,['toast_routine_enabled'=>true]);ck($pdo->inTransaction(),'outer_transaction_retained');$pdo->rollBack();ck($v->forUser($id)['toast_routine_enabled']===false,'outer_rollback');
if(!function_exists('pcntl_fork'))throw new RuntimeException('PCNTL_MISSING');
$signal=tempnam(sys_get_temp_dir(),'sokna-231hb-');unlink($signal);$result=$signal.'.result';
$pid=pcntl_fork();if($pid<0)throw new RuntimeException('fork_failed');
if($pid===0){try{$child=new UserUiPreferenceService(db());$deadline=microtime(true)+5;while(!is_file($signal)){if(microtime(true)>$deadline)throw new RuntimeException('parent_lock_timeout');usleep(10000);}$child->savePatch($id,['nav_compact'=>true]);file_put_contents($result,'PASS');exit(0);}catch(Throwable $e){file_put_contents($result,'FAIL '.$e->getMessage());exit(1);}}
$pdo->beginTransaction();$u->savePatch($id,['toast_routine_enabled'=>true]);file_put_contents($signal,'go');usleep(350000);$pdo->commit();pcntl_waitpid($pid,$code);ck(pcntl_wifexited($code)&&pcntl_wexitstatus($code)===0&&file_get_contents($result)==='PASS','concurrent_writer_finishes');@unlink($signal);@unlink($result);
$pdo=db();$u=new UserUiPreferenceService($pdo);$a=$u->forUser($id);ck($a['toast_routine_enabled']===true&&$a['nav_compact']===true&&$a['theme']==='dark'&&$a['hall_sort']==='number','concurrent_distinct_patches_preserved');
$u->savePatch($id,['toast_routine_enabled'=>false]);ck($u->forUser($otherId)===[],'isolated_after_concurrency');
echo "PASS NATIVE_EXACT_PREFERENCES_AND_DISPOSABLE_INSTALL\n";
