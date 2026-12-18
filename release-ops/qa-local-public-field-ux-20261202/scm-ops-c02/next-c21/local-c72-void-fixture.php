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
ck($balance()===20,'opening_stock_20');
[$d1,$r1]=$submit($person,$items['FREE'],'c72-local-first-post',0);
[$d2,$r2]=$submit($person,$items['FREE'],'c72-local-second-post',80000);
$id1=(int)$r1['consumption_id'];$id2=(int)$r2['consumption_id'];
ck($balance()===16&&$account($person)===80000,'actual_stock_and_charge');
$lineSnap=$pdo->query("SELECT * FROM staff_consumption_lines WHERE consumption_id IN ($id1,$id2) ORDER BY id")->fetchAll(PDO::FETCH_ASSOC);
$docSnap=$pdo->query("SELECT id,calculation_snapshot_json,menu_value_amount,benefit_amount,payable_amount FROM staff_consumptions WHERE id IN ($id1,$id2) ORDER BY id")->fetchAll(PDO::FETCH_ASSOC);
$refuse(fn()=>$cancel($person,$id1,'c72-void-first-too-early'),'staff_consumption_later_dependency','later_dependency_refused');
$refuse(fn()=>$cancel($person,$id2,'c72-void-no-confirm',false),'staff_consumption_cancel_input','missing_confirmation_refused');
$refuse(fn()=>$cancel($other,$id2,'c72-void-wrong-person'),'staff_consumption_not_found','wrong_person_refused');
ck($balance()===16&&$account($person)===80000,'refusal_no_mutation');
$r=$cancel($person,$id2,'c72-void-second');
ck($r['status']==='reversed'&&$balance()===18&&$account($person)===0,'paid_void_stock_ledger');
$n=(int)$pdo->query("SELECT COUNT(*) FROM inventory_movements WHERE inventory_item_id=$stock")->fetchColumn();
$r=$cancel($person,$id2,'c72-void-second');
ck($r['idempotent']&&$balance()===18&&$n===(int)$pdo->query("SELECT COUNT(*) FROM inventory_movements WHERE inventory_item_id=$stock")->fetchColumn(),'void_idempotent');
ck($quote($person,$items['FREE'],'c72-local-quota-check')[1]['payable_amount']===80000,'second_quota_restored');
$r=$cancel($person,$id1,'c72-void-first');
ck($balance()===20&&$account($person)===0&&$r['charge_reversal_id']===null,'free_void_no_financial_row');
ck($quote($person,$items['FREE'],'c72-local-quota-free')[1]['payable_amount']===0,'free_quota_restored');
ck($lineSnap===$pdo->query("SELECT * FROM staff_consumption_lines WHERE consumption_id IN ($id1,$id2) ORDER BY id")->fetchAll(PDO::FETCH_ASSOC)&&$docSnap===$pdo->query("SELECT id,calculation_snapshot_json,menu_value_amount,benefit_amount,payable_amount FROM staff_consumptions WHERE id IN ($id1,$id2) ORDER BY id")->fetchAll(PDO::FETCH_ASSOC),'snapshots_unchanged');
$refuse(fn()=>$core->staffConsumptionPosting()->postForPersonnel($person,$d2,$actor),'staff_consumption_already_reversed','old_post_replay_refused');
$rep=$core->staffConsumptionReports()->report(['from'=>substr($when,0,10),'to'=>substr($when,0,10),'personnel_id'=>$person],$actor);
ck((int)$rep['summary']['document_count']===0,'reversed_excluded_from_active_report');
$hist=$core->staffConsumptionWorkspace()->history($person,$actor,100);
ck(count($hist['rows'])===2&&count(array_filter($hist['rows'],fn($v)=>$v['status']==='reversed'))===2,'history_explicit_reversed');
// A posted charge already reversed through the existing ledger path must not be reversed twice.
[$d3,$r3]=$submit($other,$items['FULL'],'c72-local-other-paid',100000);
$id3=(int)$r3['consumption_id'];
$charge=(int)$pdo->query("SELECT id FROM staff_account_ledger WHERE consumption_id=$id3 AND entry_type='charge'")->fetchColumn();
$core->staffAccountService()->reverse(['entry_id'=>$charge,'reason'=>'disposable ledger correction','request_id'=>'c72-prior-finance-reversal'],$actor);
$r=$cancel($other,$id3,'c72-void-already-reversed');
ck($balance()===20&&$account($other)===0&&(int)$pdo->query("SELECT COUNT(*) FROM staff_account_ledger WHERE consumption_id=$id3 AND entry_type='charge_reversal'")->fetchColumn()===1,'existing_reversal_reused');
// Preparation claim is an explicit refusal, not an automatic stock credit.
[$d4,$r4]=$submit($other,$items['FULL'],'c72-local-claimed-post',100000);
$id4=(int)$r4['consumption_id'];$oid4=(int)$r4['order_id'];
$pdo->prepare("INSERT INTO order_preparation_claims(order_id,area_key,claimed_by_user_id,item_signature) VALUES(?,'bar',?,?)")->execute([$oid4,$actor['id'],str_repeat('a',64)]);
$refuse(fn()=>$cancel($other,$id4,'c72-void-claimed-order'),'staff_consumption_preparation_uncertain','claimed_order_refused');
ck($balance()===18&&$account($other)===100000,'claimed_refusal_no_mutation');
// Overlap and explicit override: category rule must not replace the exact item quota.
$mg->saveRule(['policy_id'=>$policy,'scope_type'=>'category','scope_id'=>$cat,'benefit_type'=>'percent','percent_bps'=>1000,'priority'=>1,'active'=>true],$actor);
ck($quote($person,$items['FREE'],'c72-local-overlap-item')[1]['payable_amount']===0,'specific_item_rule_precedence');
ck($quote($person,$items['FULL'],'c72-local-overlap-cat')[1]['payable_amount']===90000,'category_fallback');
$mg->saveOverride(['personnel_id'=>$person,'scope_type'=>'item','scope_id'=>$items['FULL'],'benefit_type'=>'fixed','fixed_amount'=>25000,'reason'=>'disposable explicit exception','active'=>true],$actor);
ck($quote($person,$items['FULL'],'c72-local-override-check')[1]['payable_amount']===75000,'stored_override_precedence');
[$d5,$r5]=$submit($person,$items['FULL'],'c72-local-ui-void-post',75000);
echo json_encode(['status'=>'PASS_C72_LOCAL_VOID_DB','checks'=>$checks,'person'=>$person,'ui_id'=>(int)$r5['consumption_id'],'stock'=>$stock,'expected_before_ui_stock'=>16,'expected_after_ui_stock'=>18,'expected_before_ui_balance'=>75000],JSON_THROW_ON_ERROR);
