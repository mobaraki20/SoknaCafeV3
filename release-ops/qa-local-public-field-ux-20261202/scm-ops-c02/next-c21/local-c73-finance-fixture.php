<?php
declare(strict_types=1);
// Only disposable CI, actual product setup/posting/account/report services.
if(getenv('GITHUB_ACTIONS')!=='true'||getenv('SOKNA_QA_DISPOSABLE')!=='YES')exit(2);
$root=$argv[1];require $root.'/Web/bootstrap.php';
$setup=new \Sokna\Local\Setup\BrowserSetupService($root,$root.'/Web');
$setup->installNew(['data_dir'=>$root.'/Data','db'=>['host'=>'127.0.0.1','port'=>'3306','name'=>'c69_staff','user'=>'root','pass'=>'fixture-db-only'],'admin_user'=>'c69-owner','admin_password'=>'C69-disposable-owner-password','cafe_name'=>'C69 Cafe','table_count'=>2]);
$cfg=require $root.'/config.php';$core=sokna_local_bootstrap($cfg);$pdo=$core->database();
function need(bool $ok,string $why):void{if(!$ok)throw new RuntimeException($why);}
$actor=$pdo->query("SELECT id,role FROM users WHERE username='c69-owner'")->fetch(PDO::FETCH_ASSOC);
need((int)$pdo->query('SELECT COUNT(*) FROM schema_migrations')->fetchColumn()===99,'MIGRATION_99');
$pdo->exec("INSERT INTO personnel(display_name,personnel_code) VALUES('C69 QA Person A','c69-a'),('C69 QA Person B','c69-b')");
$people=$pdo->query("SELECT id,personnel_code FROM personnel WHERE personnel_code IN('c69-a','c69-b')")->fetchAll(PDO::FETCH_KEY_PAIR);
$ids=array_flip($people);$person=(int)$ids['c69-a'];$other=(int)$ids['c69-b'];
$pdo->exec("INSERT INTO categories(category_key,name,audience,lifecycle_status,guest_visible,staff_visible) VALUES('qa-c69-staff','QA C69 staff','guest_staff','active',1,1)");
$cat=(int)$pdo->lastInsertId();
$st=$pdo->prepare("INSERT INTO items(item_code,category_id,name,price,available,active,lifecycle_status,guest_visible,staff_visible,preparation_station) VALUES(?,?,?,100000,1,1,'active',1,1,'hot_bar')");
$items=[];foreach(['FREE','PERCENT','FULL'] as $label){$st->execute(['QA-C69-'.$label,$cat,'C69 '.$label]);$items[$label]=(int)$pdo->lastInsertId();}
$pdo->exec("INSERT INTO menus(menu_key,name,status,sort_order) VALUES('qa-c69-staff-menu','C69 QA menu','active',0)");
$menu=(int)$pdo->lastInsertId();
$pdo->prepare('INSERT INTO menu_categories(menu_id,category_id,sort_order) VALUES(?,?,0)')->execute([$menu,$cat]);
$mi=$pdo->prepare('INSERT INTO menu_items(menu_id,item_id) VALUES(?,?)');foreach($items as $itemId)$mi->execute([$menu,$itemId]);

$mg=$core->staffBenefitManagement();$policy=$mg->savePolicy(['policy_key'=>'c70-fixture','name'=>'C70 QA daily benefits','active'=>true],$actor)['id'];
$first=$mg->saveRule(['policy_id'=>$policy,'scope_type'=>'item','scope_id'=>$items['FREE'],'benefit_type'=>'free','priority'=>10,'daily_quantity_limit'=>1,'active'=>true],$actor)['id'];
$second=$mg->saveRule(['policy_id'=>$policy,'scope_type'=>'item','scope_id'=>$items['FREE'],'benefit_type'=>'percent','percent_bps'=>2000,'priority'=>20,'daily_quantity_limit'=>1,'requires_rule_id'=>$first,'active'=>true],$actor)['id'];
$food=$mg->saveRule(['policy_id'=>$policy,'scope_type'=>'item','scope_id'=>$items['PERCENT'],'benefit_type'=>'percent','percent_bps'=>3000,'priority'=>10,'daily_quantity_limit'=>1,'requires_rule_id'=>$first,'active'=>true],$actor)['id'];
$mg->assignProfile(['personnel_id'=>$person,'policy_id'=>$policy,'active'=>true],$actor);
$mg->assignProfile(['personnel_id'=>$other,'policy_id'=>$policy,'active'=>true],$actor);


$checks=[];function ck($v,$name){global $checks;need($v,$name);$checks[$name]=true;}
$when=$core->businessClock()->assignment()['business_date'].' 12:00:00';
$pdo->exec("INSERT INTO settings(setting_key,setting_value) VALUES('module.inventory.enabled','1'),('inventory_initialized','1'),('inventory_reconciliation_required','0') ON DUPLICATE KEY UPDATE setting_value=VALUES(setting_value)");
$pdo->exec("INSERT INTO inventory_items(item_code,name,category,base_unit,default_department,review_status,active) VALUES('QA-C72-STOCK','C72 disposable ingredient','ingredient','count','shared','ready',1)");
$stock=(int)$pdo->lastInsertId();
foreach($items as $item){$pdo->prepare("INSERT INTO inventory_recipe_versions(menu_item_id,version_no,status,review_status,created_by_user_id) VALUES(?,1,'active','ready',?)")->execute([$item,$actor['id']]);$rv=(int)$pdo->lastInsertId();$pdo->prepare("INSERT INTO inventory_recipe_components(recipe_version_id,inventory_item_id,quantity_base) VALUES(?,?,2)")->execute([$rv,$stock]);}
$core->inventory()->recordManualAdjustment(['item_id'=>$stock,'quantity_major'=>'20','kind'=>'count_adjustment','direction'=>'add','department'=>'shared','request_id'=>'c72-opening-stock','note'=>'disposable QA opening'],$actor);
$balance=fn()=> (int)$pdo->query("SELECT COALESCE(SUM(quantity_base),0) FROM inventory_movements WHERE inventory_item_id=".$stock)->fetchColumn();
$account=fn($p)=>(int)$core->staffAccountService()->account($p,$actor)['balance'];
$quote=function($p,$item,$key)use($core,$actor,$when){$d=['items'=>[['id'=>$item,'quantity'=>1]],'occurred_at'=>$when,'request_token'=>$key];$q=$core->staffConsumptionWorkspace()->quoteForPersonnel($p,$d,$actor)['quote'];$d['confirmation_signature']=$q['confirmation_signature'];return [$d,$q];};
$submit=function($p,$item,$key,$amount)use($quote,$core,$actor){[$d,$q]=$quote($p,$item,$key);need($q['payable_amount']===$amount,'quote_'.$key);$r=$core->staffConsumptionPosting()->postForPersonnel($p,$d,$actor);need($r['payable_amount']===$amount,'post_'.$key);return [$d,$r];};
$cancel=fn($p,$id,$key,$confirm=true)=>$core->staffConsumptionPosting()->cancelUnconsumed(['personnel_id'=>$p,'consumption_id'=>$id,'reason'=>'disposable unconsumed correction','request_id'=>$key,'confirm_not_consumed'=>$confirm],$actor);
$refuse=function($fn,$code,$name){try{$fn();throw new RuntimeException('unexpected_success_'.$name);}catch(Throwable $e){ck(($e->errorCode??'')===$code,$name);}};

$receipt=$root.'/c73-financial-regression.json';
function saveReceipt(string $status, array $extra=[]):void{global $receipt,$checks;file_put_contents($receipt,json_encode(['status'=>$status,'checks'=>$checks,'production_authorized'=>false,'exact_product_overlay'=>false]+$extra,JSON_THROW_ON_ERROR|JSON_PRETTY_PRINT));}
try{
 ck($balance()===20,'opening_stock');
 [$data,$posted]=$submit($person,$items['FULL'],'c73-personnel-post-1',100000);
 $id=(int)$posted['consumption_id'];$order=(int)$posted['order_id'];
 $paid=$core->staffAccountService()->payment(['personnel_id'=>$person,'amount'=>100000,'payment_method'=>'cash','request_id'=>'c73-payment-1'],$actor);
 ck($account($person)===0&&$balance()===18,'paid_staff_actual_balance');
 $snapshot=function()use($pdo){
  $data=[];foreach(['staff_consumptions','staff_consumption_lines','staff_account_ledger','orders','order_items','order_status_history','whole_order_cancellations','inventory_movements','inventory_order_events','print_jobs','audit_log'] as $name)$data[$name]=$pdo->query("SELECT * FROM ".$name." ORDER BY id")->fetchAll(PDO::FETCH_ASSOC);
  return hash('sha256',json_encode($data,JSON_THROW_ON_ERROR));
 };
 $before=$snapshot();
 $refuse(fn()=>$cancel($person,$id,'c73-underflow-void'),'staff_account_balance_underflow','paid_staff_void_underflow_refused');
 ck($snapshot()===$before&&$balance()===18&&$account($person)===0&&!$pdo->inTransaction(),'full_transaction_rollback_after_finance_refusal');
 ck($pdo->query("SELECT status FROM staff_consumptions WHERE id=".$id)->fetchColumn()==='posted','original_staff_doc_preserved');
 $core->staffAccountService()->reverse(['entry_id'=>$paid['id'],'reason'=>'disposable payment correction','request_id'=>'c73-payment-reversal'],$actor);
 ck($account($person)===100000&&$balance()===18,'payment_reversal_does_not_restore_stock');
 $void=$cancel($person,$id,'c73-paid-void-after-payment-reversal');
 ck($void['status']==='reversed'&&$balance()===20&&$account($person)===0,'valid_void_after_payment_reversal');
 $clock=$core->businessClock()->assignment();$table=(int)$pdo->query("SELECT id FROM cafe_tables ORDER BY id LIMIT 1")->fetchColumn();
 $pdo->prepare("INSERT INTO table_sessions(public_token,table_id,status,live_table_guard,business_date,business_shift_key,business_shift_label,business_cutoff_snapshot) VALUES(?,?,'active',?,?,?,?,?)")->execute(['qa-c73-normal-session',$table,$table,$clock['business_date'],$clock['shift_key'],$clock['shift_label'],$clock['cutoff']]);
 $session=(int)$pdo->lastInsertId();
 $normal=$core->orders()->commit(['source'=>'staff','actor_user_id'=>(int)$actor['id'],'table_id'=>$table,'session_id'=>$session,'client_token'=>'qa-c73-normal-order-0001','items'=>[['id'=>$items['FULL'],'quantity'=>1]]]);
 $oid=(int)$normal['order_id'];
 ck($balance()===18&&$normal['order_context']==='table_service','normal_order_actual_inventory');
 $args=['order_id'=>$oid,'request_id'=>'c73-normal-order-cancel','reason'=>'disposable normal cancellation'];
 $normalVoid=$core->orderStaffActions()->cancelWholeOrder($args,$actor);
 ck($normalVoid['status']==='cancelled'&&!$normalVoid['idempotent']&&$balance()===20,'normal_order_stock_restored');
 $digest=$snapshot();
 $again=$core->orderStaffActions()->cancelWholeOrder($args,$actor);
 ck($again['idempotent']&&$snapshot()===$digest,'normal_order_retry_no_mutation');
 ck((int)$pdo->query("SELECT COUNT(*) FROM staff_consumptions WHERE order_id=".$oid)->fetchColumn()===0&&$account($person)===0,'normal_order_no_staff_side_effect');
 saveReceipt('PASS_C73_EXACT_232A_FINANCIAL_ROLLBACK_AND_NORMAL_CANCELLATION');
 echo 'PASS C73 exact 232A financial rollback and normal cancellation';
}catch(Throwable $e){saveReceipt('FAIL',['error_code'=>(string)($e->errorCode??$e->getMessage())]);throw $e;}
