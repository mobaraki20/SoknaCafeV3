<?php
declare(strict_types=1);
// Existing N21-015 lifecycle criterion; isolated CI database only.
if(PHP_SAPI!=='cli'||getenv('GITHUB_ACTIONS')!=='true'||$argc!==3)exit(2);
$root=$argv[1];$output=$argv[2];
require $root.'/src/Domain/Printing/PrintException.php';
require $root.'/src/Domain/Printing/PrintTemplatePackageService.php';
use Sokna\Local\Domain\Printing\PrintException;
use Sokna\Local\Domain\Printing\PrintTemplatePackageService;
$pdo=new PDO('mysql:host=127.0.0.1;port=3306;dbname=sokna_print_qa;charset=utf8mb4','root','disposable-ci-only',[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION,PDO::ATTR_EMULATE_PREPARES=>false]);
if($pdo->query('SELECT DATABASE()')->fetchColumn()!=='sokna_print_qa')throw new RuntimeException('Unexpected database');
if((int)$pdo->query('SELECT COUNT(*) FROM information_schema.tables WHERE table_schema=DATABASE()')->fetchColumn()!==0)throw new RuntimeException('Expected empty disposable database');
foreach(['0001_m2_platform_core.sql','0025_g4_print_template_packages.sql'] as $name){
 $sql=file_get_contents($root.'/database/migrations/'.$name);
 $sql=preg_replace('/^--.*$/m','',$sql);
 foreach(explode(';',$sql) as $stmt)if(trim($stmt)!=='')$pdo->exec($stmt);
}
$pdo->exec("INSERT INTO users(id,username,password_hash,display_name,role) VALUES(1,'qa-admin','not-a-login','Synthetic admin','admin')");
$pdo->exec("INSERT INTO settings(setting_key,setting_value) VALUES('cafe.name','کافه آزمایشی')");
$service=new PrintTemplatePackageService($pdo);$actor=['id'=>1,'role'=>'admin'];$checks=[];
function need(bool $ok,string $label):void{global $checks;$checks[]=['id'=>$label,'pass'=>$ok];if(!$ok)throw new RuntimeException($label);}
function reject(callable $fn,string $code,string $label):void{try{$fn();}catch(PrintException $e){need($e->errorCode===$code,$label);return;}need(false,$label);}
function packDoc(string $key,string $kind,string $version,int $size):string{return json_encode(['format'=>PrintTemplatePackageService::FORMAT,'template_key'=>$key,'name'=>'قالب آزمایشی','version'=>$version,'document_kind'=>$kind,'description'=>'QA fixture','template'=>['base_font_size'=>$size]],JSON_UNESCAPED_UNICODE|JSON_THROW_ON_ERROR);}
function row(int $id):array|false{global $pdo;$q=$pdo->prepare('SELECT * FROM print_template_packages WHERE id=?');$q->execute([$id]);return $q->fetch(PDO::FETCH_ASSOC);}
function active(string $kind):int{global $pdo;$q=$pdo->prepare('SELECT package_id FROM print_template_activations WHERE document_kind=?');$q->execute([$kind]);return (int)$q->fetchColumn();}
try{
 $a=$service->import(packDoc('qa-customer','customer','1.0.0',23),$actor);$id=$a['package_id'];$original=row($id);
 need(!$a['deduplicated']&&active('customer')===0,'import_does_not_activate');
 $dup=$service->import(packDoc('qa-customer','customer','1.0.0',23),$actor);
 need($dup['deduplicated']&&$dup['package_id']===$id,'identical_import_is_idempotent');
 reject(fn()=>$service->import(packDoc('qa-customer','customer','1.0.0',24),$actor),'print_template_version_conflict','same_version_different_content_rejected');
 $service->activate($id,$actor);need(active('customer')===$id,'explicit_activate');
 $p=$service->import(packDoc('qa-preparation','preparation','1.0.0',25),$actor)['package_id'];$service->activate($p,$actor);
 need(active('customer')===$id&&active('preparation')===$p,'separate_document_kinds');
 $v=$service->saveVersion($id,['version'=>'1.0.1','template'=>['base_font_size'=>28]],$actor);$next=$v['package_id'];
 need($next!==$id&&$v['suggested_next_version']==='1.0.2'&&active('customer')===$id,'save_new_version_not_activation');
 need(row($id)===$original,'original_package_byte_values_immutable');
 $same=$service->saveVersion($id,['version'=>'1.0.1','template'=>['base_font_size'=>28]],$actor);
 need($same['deduplicated']&&$same['package_id']===$next,'save_retry_idempotent');
 reject(fn()=>$service->saveVersion($id,['version'=>'1.0.1','template'=>['base_font_size'=>29]],$actor),'print_template_version_conflict','save_version_conflict_rejected');
 reject(fn()=>$service->saveVersion($id,['version'=>'1.0.2','template'=>['base_font_size'=>200]],$actor),'print_template_range','unsafe_template_value_rejected');
 reject(fn()=>$service->activate($next,['id'=>1,'role'=>'operator']),'forbidden','non_admin_activation_rejected');
 need(active('customer')===$id,'rejected_actions_preserve_activation');
 $service->activate($next,$actor);
 $payload=['document_kind'=>'customer','title'=>'نام تاریخی مجموعه','invoice_number'=>'INV-QA','total'=>120000];
 $applied=$service->applyActive($payload);
 need(active('customer')===$next&&$applied['template']['base_font_size']===28&&$applied['title']===$payload['title']&&$applied['invoice_number']===$payload['invoice_number']&&$applied['total']===120000,'new_active_template_applied_without_changing_document_fields');
 reject(fn()=>$service->delete($next,$actor),'print_template_delete_active','active_version_cannot_be_deleted');
 $other=$service->import(packDoc('qa-other','customer','1.0.0',30),$actor)['package_id'];
 reject(fn()=>$service->rollback($other,$actor),'print_template_rollback_family','rollback_to_other_family_rejected');
 need(active('customer')===$next,'failed_rollback_preserves_active');
 $rb=$service->rollback($id,$actor);
 need($rb['rolled_back_from']===$next&&active('customer')===$id&&$service->applyActive($payload)['template']['base_font_size']===23,'rollback_restores_previous_version');
 need($service->rollback($id,$actor)['already_active']===true,'rollback_retry_no_mutation');
 need(active('preparation')===$p&&row($id)===$original,'rollback_preserves_other_kind_and_original_bytes');
 $service->delete($next,$actor);need(row($next)===false,'inactive_version_removal');
 $actions=$pdo->query('SELECT action,COUNT(*) n FROM audit_log GROUP BY action ORDER BY action')->fetchAll(PDO::FETCH_KEY_PAIR);
 need((int)($actions['printing.template_version_created']??0)===1&&(int)($actions['printing.template_rolled_back']??0)===1&&(int)($actions['printing.template_deleted']??0)===1,'audit_records_once_per_actual_change');
 $result=['status'=>'PASS','criterion'=>'N21-015','scope'=>'actual exact Local PHP service and original schema on disposable MariaDB; normal lifecycle only, not UI, concurrent races, or field acceptance','database_version'=>$pdo->query('SELECT VERSION()')->fetchColumn(),'checks'=>$checks,'audit_counts'=>$actions,'field_host_tested'=>false,'production_authorized'=>false];
}catch(Throwable $e){$result=['status'=>'FAIL','criterion'=>'N21-015','checks'=>$checks,'error'=>$e->getMessage(),'field_host_tested'=>false,'production_authorized'=>false];}
$result['source_files']=[];foreach(['src/Domain/Printing/PrintTemplatePackageService.php','src/Domain/Printing/PrintException.php','database/migrations/0001_m2_platform_core.sql','database/migrations/0025_g4_print_template_packages.sql'] as $path)$result['source_files'][$path]=hash_file('sha256',$root.'/'.$path);
file_put_contents($output,json_encode($result,JSON_PRETTY_PRINT|JSON_UNESCAPED_UNICODE|JSON_THROW_ON_ERROR)."\n");
echo json_encode($result,JSON_PRETTY_PRINT|JSON_UNESCAPED_UNICODE)."\n";
exit($result['status']==='PASS'?0:1);
