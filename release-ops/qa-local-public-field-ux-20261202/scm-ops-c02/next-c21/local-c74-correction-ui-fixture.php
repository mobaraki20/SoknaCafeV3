<?php
declare(strict_types=1);
// Only disposable CI, actual product setup/posting/account/report services.
if(getenv('GITHUB_ACTIONS')!=='true'||getenv('SOKNA_QA_DISPOSABLE')!=='YES')exit(2);
$root=$argv[1];require $root.'/Web/bootstrap.php';
$setup=new \Sokna\Local\Setup\BrowserSetupService($root,$root.'/Web');
try{$setup->installNew(['data_dir'=>$root.'/Data','db'=>['host'=>'127.0.0.1','port'=>'3306','name'=>'c69_staff','user'=>'root','pass'=>'fixture-db-only'],'admin_user'=>'c69-owner','admin_password'=>'C69-disposable-owner-password','cafe_name'=>'C69 Cafe','table_count'=>2]);}catch(Throwable $e){
 // The fixture is disposable. Stop the acceptance and diagnose its failed migration independently.
 $diag=['status'=>'SETUP_FAILED','setup_code'=>$e->errorCode??get_class($e),'checks'=>[],'production_authorized'=>false];
 try{$cfg=require $root.'/config.php';$core=sokna_local_bootstrap($cfg);$pdo=$core->database();$diag['latest_migrations']=$pdo->query('SELECT version FROM schema_migrations ORDER BY version DESC LIMIT 3')->fetchAll(PDO::FETCH_COLUMN);$diag['migration_count']=(int)$pdo->query('SELECT COUNT(*) FROM schema_migrations')->fetchColumn();$core->migrations()->migrate();$diag['migration_diagnostic']='No failure from migration retry';}catch(Throwable $x){$diag['migration_diagnostic']=get_class($x);$diag['migration_version']=$x->migrationVersion??null;$diag['statement_ordinal']=$x->statementOrdinal??null;$diag['database_errno']=$x->mysqlErrno??null;$diag['database_message']=$x->databaseMessage??$x->getMessage();}
 file_put_contents($root.'/c74-correction.json',json_encode($diag,JSON_THROW_ON_ERROR|JSON_PRETTY_PRINT));throw $e;
}
$cfg=require $root.'/config.php';$core=sokna_local_bootstrap($cfg);$pdo=$core->database();
function need(bool $ok,string $why):void{if(!$ok)throw new RuntimeException($why);}
$actor=$pdo->query("SELECT id,role FROM users WHERE username='c69-owner'")->fetch(PDO::FETCH_ASSOC);
need((int)$pdo->query('SELECT COUNT(*) FROM schema_migrations')->fetchColumn()===100,'MIGRATION_100');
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



[$data,$posted]=$submit($person,$items['FULL'],'c74-browser-original',100000);
$id=(int)$posted['consumption_id'];
$physical=['staff_consumptions','staff_consumption_lines','orders','order_items','inventory_movements','inventory_order_events','print_jobs'];
function digestTables(PDO $pdo,array $tables):string{$d=[];foreach($tables as $t)$d[$t]=$pdo->query("SELECT * FROM ".$t." ORDER BY id")->fetchAll(PDO::FETCH_ASSOC);return hash('sha256',json_encode($d,JSON_THROW_ON_ERROR));}
file_put_contents($root.'/ui-fixture.json',json_encode(['id'=>$id,'person'=>$person,'physical_digest'=>digestTables($pdo,$physical),'stock'=>$stock],JSON_THROW_ON_ERROR));
