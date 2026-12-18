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
$day=$core->businessClock()->assignment()['business_date'];$when=$day.' 12:00:00';$checks=[];$seq=0;
function record(bool $ok,string $why):void{global $checks;need($ok,$why);$checks[$why]=true;}
function quote(int $pid,array $rows,string $at):array{global $core,$actor,$items,$seq;$data=['items'=>array_map(fn($r)=>['id'=>$items[$r[0]],'quantity'=>$r[1]],$rows),'occurred_at'=>$at,'request_token'=>'c70-qa-post-token-'.(++$seq)];$q=$core->staffConsumptionWorkspace()->quoteForPersonnel($pid,$data,$actor)['quote'];$data['confirmation_signature']=$q['confirmation_signature'];return [$data,$q];}
function post(int $pid,array $pair,int $amount,string $label):array{global $core,$actor;[$data,$q]=$pair;record($q['payable_amount']===$amount,$label.'_quote');$result=$core->staffConsumptionPosting()->postForPersonnel($pid,$data,$actor);record($result['payable_amount']===$amount,$label.'_post');record(($amount===0)===($result['staff_account_charge_id']===null),$label.'_ledger');return $result;}
$before=quote($person,[['PERCENT',1]],$when);record($before[1]['payable_amount']===100000,'food_before_first_free_full_price');
$stale=quote($person,[['FREE',1]],$when);
$pair=quote($person,[['FREE',2]],$when);
record(count($pair[1]['lines'][0]['daily_allocations'])===2,'two_units_one_line_allocated_separately');
record($pair[1]['lines'][0]['daily_allocations'][0]['resolution']['source_id']===$first&&$pair[1]['lines'][0]['daily_allocations'][1]['resolution']['source_id']===$second,'ordered_first_second_rule');
$x=post($person,$pair,80000,'two_drinks');
$again=$core->staffConsumptionPosting()->postForPersonnel($person,$pair[0],$actor);record($again['duplicate']&&$again['consumption_id']===$x['consumption_id'],'idempotent_retry_no_quota_reuse');
try{$core->staffConsumptionPosting()->postForPersonnel($person,$stale[0],$actor);throw new RuntimeException('STALE_QUOTE_ACCEPTED');}catch(\Sokna\Local\Domain\StaffConsumption\StaffConsumptionException $e){record($e->errorCode==='quote_changed','stale_quote_rejected_after_quota_consumed');}
post($person,quote($person,[['FREE',1]],$when),100000,'third_drink_full_price');
post($person,quote($person,[['PERCENT',1]],$when),70000,'food_after_first_free');
post($person,quote($person,[['PERCENT',1]],$when),100000,'food_quota_exhausted');
post($other,quote($other,[['FREE',1]],$when),0,'other_person_independent_free');
post($other,quote($other,[['FREE',1]],$when),80000,'other_person_second');
$next=(new DateTimeImmutable($day))->modify('+1 day')->format('Y-m-d').' 12:00:00';record(quote($person,[['FREE',1]],$next)[1]['payable_amount']===0,'new_business_day_quota');
$account=$core->staffAccountService()->account($person,$actor);record((int)$account['balance']===350000,'account_actual_payable_only');
$report=$core->staffConsumptionReports()->report(['from'=>$day,'to'=>$day,'personnel_id'=>$person],$actor);
record((int)$report['summary']['document_count']===4&&(int)$report['summary']['menu_value_amount']===500000&&(int)$report['summary']['benefit_amount']===150000&&(int)$report['summary']['payable_amount']===350000,'report_reconciles_real_documents');
record((int)$pdo->query("SELECT COUNT(*) FROM staff_account_ledger WHERE amount_delta=0")->fetchColumn()===0,'no_zero_ledger');
try{$mg->saveRule(['id'=>$first,'policy_id'=>$policy,'scope_type'=>'item','scope_id'=>$items['FREE'],'benefit_type'=>'free','priority'=>10,'daily_quantity_limit'=>1,'requires_rule_id'=>$second,'active'=>true],$actor);throw new RuntimeException('CYCLE_ACCEPTED');}catch(\Sokna\Local\Domain\StaffConsumption\StaffConsumptionException $e){record($e->errorCode==='benefit_rule_cycle','cyclic_dependency_refused');}
echo json_encode(['status'=>'PASS_F06_DAILY_RULES_DB_SOURCE_ONLY','checks'=>$checks,'business_date'=>$day,'production_authorized'=>false,'browser_configuration_tested'=>false,'true_parallel_race_tested'=>false,'reversal_tested'=>false,'upgrade_migration_tested'=>false],JSON_THROW_ON_ERROR);
