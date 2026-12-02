<?php
declare(strict_types=1);
// Disposable GitHub Actions only. No production host, credentials or application data.
if(PHP_SAPI!=='cli'||getenv('GITHUB_ACTIONS')!=='true'||getenv('SOKNA_QUIET_SQL_QA')!=='YES'||$argc!==2)throw new RuntimeException('DISPOSABLE_ONLY');
$root=$argv[1];
foreach(['Core/IdentityRepository.php','Core/PdoIdentityRepository.php','Domain/Account/UserUiPreferenceService.php','Domain/Printing/PrintException.php','Domain/Printing/PrintTemplatePackageService.php','Domain/Printing/PrintService.php'] as $f)require $root.'/src/'.$f;
use Sokna\Local\Core\PdoIdentityRepository;
use Sokna\Local\Domain\Account\UserUiPreferenceService;
use Sokna\Local\Domain\Printing\PrintService;
use Sokna\Local\Domain\Printing\PrintTemplatePackageService;
use Sokna\Local\Domain\Printing\PrintException;
function connection(): PDO{return new PDO('mysql:host=127.0.0.1;port=3306;dbname=sokna_quiet_qa;charset=utf8mb4','root','disposable-quiet-qa',[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION,PDO::ATTR_EMULATE_PREPARES=>false]);}
$pdo=connection();if((int)$pdo->query('SELECT COUNT(*) FROM information_schema.tables WHERE table_schema=DATABASE()')->fetchColumn()!==0)throw new RuntimeException('empty_disposable_database_required');
foreach(['0001_m2_platform_core.sql','0015_m8_printing.sql','0067_user_ui_preferences.sql'] as $name){$sql=preg_replace('/^--.*$/m','',file_get_contents($root.'/database/migrations/'.$name));foreach(explode(';',$sql) as $stmt)if(trim($stmt)!=='')$pdo->exec($stmt);}
$pdo->exec("INSERT INTO users(id,username,password_hash,display_name,role,active) VALUES(1,'qa-one','not-a-login','QA One','operator',1),(2,'qa-two','not-a-login','QA Two','operator',1),(3,'qa-inactive','not-a-login','Inactive','operator',0)");
$checks=[];function ck(bool $b,string $label):void{global $checks;if(!$b)throw new RuntimeException($label);$checks[]=$label;echo 'PASS '.$label.PHP_EOL;}
$u=new UserUiPreferenceService($pdo);
ck($u->forUser(1)===[],'new_user_default_no_preference');
ck($u->savePatch(1,['theme'=>'dark','toast_routine_enabled'=>true])===['theme'=>'dark','toast_routine_enabled'=>true],'strict_boolean_save');
$other=new UserUiPreferenceService(connection());ck($other->forUser(1)['toast_routine_enabled']===true,'fresh_connection_reads_persisted_value');
ck($other->forUser(2)===[],'different_user_isolated');
$other->savePatch(1,['hall_sort'=>'number']);ck($u->forUser(1)['toast_routine_enabled']===true&&$u->forUser(1)['hall_sort']==='number','unrelated_patch_preserves_setting');
$u->savePatch(1,['toast_routine_enabled'=>false]);ck($other->forUser(1)['toast_routine_enabled']===false,'false_persists');
$other->savePatch(1,['toast_routine_enabled'=>'true']);ck($u->forUser(1)['toast_routine_enabled']===false,'invalid_string_does_not_override');
$pdo->beginTransaction();$u->savePatch(1,['toast_routine_enabled'=>true]);ck($pdo->inTransaction(),'outer_transaction_not_committed');$pdo->rollBack();ck($other->forUser(1)['toast_routine_enabled']===false,'outer_rollback_preserves_previous');
// Two writers from separate DB sessions: second patch must see the row after first commit.
if(!function_exists('pcntl_fork'))throw new RuntimeException('pcntl_required');
// Fork before starting the transaction. Child uses only a fresh connection, parent releases row lock after child begins.
$signal=tempnam(sys_get_temp_dir(),'sokna-qa-');unlink($signal);$result=$signal.'.result';
$pid=pcntl_fork();if($pid<0)throw new RuntimeException('fork_failed');
if($pid===0){try{$child=new UserUiPreferenceService(connection());$deadline=microtime(true)+5;while(!is_file($signal)){if(microtime(true)>$deadline)throw new RuntimeException('parent_lock_timeout');usleep(10000);}$child->savePatch(1,['nav_compact'=>true]);file_put_contents($result,'PASS');exit(0);}catch(Throwable $e){file_put_contents($result,'FAIL '.$e->getMessage());exit(1);}}
$pdo->beginTransaction();$u->savePatch(1,['toast_routine_enabled'=>true]);file_put_contents($signal,'go');usleep(350000);$pdo->commit();pcntl_waitpid($pid,$code);ck(pcntl_wifexited($code)&&pcntl_wexitstatus($code)===0&&file_get_contents($result)==='PASS','concurrent_writer_finishes');@unlink($signal);@unlink($result);
// Forked PDO handles can close parent connection; reconnect for independent readback.
$pdo=connection();$u=new UserUiPreferenceService($pdo);$v=$u->forUser(1);ck($v['toast_routine_enabled']===true&&$v['nav_compact']===true&&$v['theme']==='dark','concurrent_merge_preserves_both');
// Use real print enqueue/receipt services and original schema. Synthetic payloads only.
$identity=new PdoIdentityRepository($pdo);$service=new PrintService($pdo,$identity,new PrintTemplatePackageService($pdo));
$pdo->exec("UPDATE print_destinations SET active=1 WHERE destination_key IN ('prep_shared','customer_receipt')");
$cases=[['preparation_round','prep:reprint:order:','order_reprint','preparation_reprint','prep_shared'],['preparation_account','prep:reprint:all:session:','session_preparation_reprint','preparation_reprint','prep_shared'],['customer_preview','account:preview:session:','account_preview','customer_account_preview','customer_receipt'],['customer_receipt','receipt:reprint:settlement:','settlement_reprint','customer_receipt_reprint','customer_receipt']];
foreach($cases as $i=>[$kind,$prefix,$entity,$jobType,$dest]){
  $entityId=10+$i;$request='qa-print-receipt-'.$i;$key=$prefix.$entityId.':'.$request;$payload=['qa'=>true,'id'=>$entityId];
  $pdo->beginTransaction();$a=$service->enqueueTx($jobType,$dest,$payload,$entity,(string)$entityId,1,$key);$pdo->commit();
  $receipt=$service->operationalPrintReceipt($kind,$entityId,$request,['id'=>1]);ck($receipt===['found'=>true,'request_id'=>$request,'job_id'=>$a['job_id'],'status'=>'pending'],$kind.'_exact_owner_receipt');
  ck($service->operationalPrintReceipt($kind,$entityId,$request,['id'=>2])['found']===false,$kind.'_other_user_no_receipt');
  ck($service->operationalPrintReceipt($kind,$entityId+100,$request,['id'=>1])['found']===false,$kind.'_wrong_entity_no_receipt');
  $pdo->beginTransaction();$b=$service->enqueueTx($jobType,$dest,$payload,$entity,(string)$entityId,1,$key);$pdo->commit();ck($b['duplicate']===true&&$b['job_id']===$a['job_id'],$kind.'_same_id_no_second_job');
  $pdo->prepare("UPDATE print_jobs SET status='submitted' WHERE id=?")->execute([$a['job_id']]);ck($service->operationalPrintReceipt($kind,$entityId,$request,['id'=>1])['status']==='submitted',$kind.'_readback_status');
}
try{$service->operationalPrintReceipt('preparation_round',10,'qa-print-receipt-0',['id'=>3]);throw new RuntimeException('inactive_not_denied');}catch(PrintException $e){ck($e->errorCode==='forbidden','inactive_user_denied');}
ck((int)$pdo->query('SELECT COUNT(*) FROM print_jobs')->fetchColumn()===4,'exactly_four_jobs');
echo json_encode(['status'=>'PASS','checks'=>$checks,'database_version'=>$pdo->query('SELECT VERSION()')->fetchColumn(),'scope'=>'real MariaDB service methods with synthetic fixtures; not browser, production, or physical printer','field_host_tested'=>false],JSON_THROW_ON_ERROR).PHP_EOL;
