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
need((int)$pdo->query('SELECT COUNT(*) FROM schema_migrations')->fetchColumn()===(int)$argv[2],'EXACT_ORIGIN_LEDGER');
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
$mg=$core->staffBenefitManagement();$policy=$mg->savePolicy(['policy_key'=>'c69-fixture','name'=>'C69 QA benefits','active'=>true],$actor)['id'];
$mg->saveRule(['policy_id'=>$policy,'scope_type'=>'item','scope_id'=>$items['FREE'],'benefit_type'=>'free','active'=>true],$actor);
$mg->saveRule(['policy_id'=>$policy,'scope_type'=>'item','scope_id'=>$items['PERCENT'],'benefit_type'=>'percent','percent_bps'=>3000,'active'=>true],$actor);
$mg->assignProfile(['personnel_id'=>$person,'policy_id'=>$policy,'active'=>true],$actor);
$mg->assignProfile(['personnel_id'=>$other,'policy_id'=>0,'active'=>true],$actor);
$day=$core->businessClock()->assignment()['business_date'];
$when=$day.' 12:00:00';$posted=[];
foreach([[$person,'FREE',0],[$person,'PERCENT',70000],[$person,'FULL',100000],[$other,'FULL',100000]] as $i=>$row){
 [$pid,$label,$amount]=$row;$data=['items'=>[['id'=>$items[$label],'quantity'=>1]],'occurred_at'=>$when,'request_token'=>'c69-qa-post-token-'.$i];
 $quote=$core->staffConsumptionWorkspace()->quoteForPersonnel($pid,$data,$actor)['quote'];
 need($quote['payable_amount']===$amount,'QUOTE_'.$i);
 $data['confirmation_signature']=$quote['confirmation_signature'];
 $result=$core->staffConsumptionPosting()->postForPersonnel($pid,$data,$actor);
 need($result['payable_amount']===$amount&&$result['business_date']===$day,'POST_'.$i);
 need(($amount===0)===($result['staff_account_charge_id']===null),'ZERO_CHARGE_'.$i);
 $posted[]=['personnel_id'=>$pid,'label'=>$label,'code'=>$result['public_code'],'payable'=>$amount,'id'=>$result['consumption_id']];
}
$report=$core->staffConsumptionReports()->report(['from'=>$day,'to'=>$day,'personnel_id'=>$person],$actor);
$account=$core->staffAccountService()->account($person,$actor);
need((int)$report['summary']['document_count']===3&&(int)$report['summary']['menu_value_amount']===300000&&(int)$report['summary']['benefit_amount']===130000&&(int)$report['summary']['payable_amount']===170000,'REPORT_FACTS');
need((int)$account['balance']===170000&&count($account['history'])===2,'LEDGER_ONLY_REAL_DEBT');
need((int)$pdo->query("SELECT COUNT(*) FROM staff_account_ledger WHERE amount_delta=0")->fetchColumn()===0,'NO_ZERO_LEDGER');
need((int)$pdo->query("SELECT COUNT(*) FROM orders WHERE order_context='staff_consumption'")->fetchColumn()===4,'STAFF_ORDER_CONTEXT');

$tables=['staff_benefit_policies','staff_benefit_policy_rules','staff_benefit_profiles','staff_benefit_overrides','staff_consumptions','staff_consumption_lines','staff_account_ledger','orders','order_items','personnel'];
$snapshot=[];
foreach($tables as $t){$rows=$pdo->query("SELECT * FROM `$t` ORDER BY id")->fetchAll(PDO::FETCH_ASSOC);$snapshot[$t]=$rows;}
$ledger=$pdo->query('SELECT version FROM schema_migrations ORDER BY version')->fetchAll(PDO::FETCH_COLUMN);
echo json_encode(['person'=>$person,'other'=>$other,'day'=>$day,'items'=>$items,'snapshot'=>$snapshot,'ledger'=>$ledger,'balance'=>170000],JSON_THROW_ON_ERROR);
