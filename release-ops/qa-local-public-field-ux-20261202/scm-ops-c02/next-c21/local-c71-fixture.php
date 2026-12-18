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

$pdo->exec("INSERT INTO personnel(display_name,personnel_code) VALUES('C71 QA Race','c71-race'),('C71 QA Browser','c71-browser')");
$race=(int)$pdo->query("SELECT id FROM personnel WHERE personnel_code='c71-race'")->fetchColumn();
$browser=(int)$pdo->query("SELECT id FROM personnel WHERE personnel_code='c71-browser'")->fetchColumn();
$mg->assignProfile(['personnel_id'=>$race,'policy_id'=>$policy,'active'=>true],$actor);
$day=$core->businessClock()->assignment()['business_date'];$when=$day.' 12:00:00';
$inputs=[];
foreach([1,2] as $i){
 $d=['items'=>[['id'=>$items['FREE'],'quantity'=>1]],'occurred_at'=>$when,'request_token'=>'c71-parallel-consumption-'.$i];
 $q=$core->staffConsumptionWorkspace()->quoteForPersonnel($race,$d,$actor)['quote'];
 need($q['payable_amount']===0,'PARALLEL_SAME_FREE_QUOTE');
 $d['confirmation_signature']=$q['confirmation_signature'];$inputs[]=$d;
}
// A separate person's account gives actual multi-row data for layout without
// changing the concurrent claimant's quota.
foreach([['FREE',0],['FREE',80000],['FULL',100000]] as $i=>$row){
 $d=['items'=>[['id'=>$items[$row[0]],'quantity'=>1]],'occurred_at'=>$when,'request_token'=>'c71-account-consumption-'.$i];
 $q=$core->staffConsumptionWorkspace()->quoteForPersonnel($person,$d,$actor)['quote'];
 need($q['payable_amount']===$row[1],'LAYOUT_QUOTE');
 $d['confirmation_signature']=$q['confirmation_signature'];
 $r=$core->staffConsumptionPosting()->postForPersonnel($person,$d,$actor);need($r['payable_amount']===$row[1],'LAYOUT_POST');
}
echo json_encode(['person'=>$person,'race'=>$race,'browser'=>$browser,'policy'=>$policy,'first'=>$first,'second'=>$second,'food'=>$food,'items'=>$items,'day'=>$day,'inputs'=>$inputs],JSON_THROW_ON_ERROR);
