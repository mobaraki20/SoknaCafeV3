<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES'||getenv('RUNNER_ENVIRONMENT')!=='github-hosted'||getenv('QA_DB_PASSWORD')!=='synthetic-cp116-ci-only')exit(2);
$root=realpath($argv[1]);$base=realpath($argv[2]);$out=$argv[3];
if(!$root||!$base||basename($root)!=='HK'||basename($base)!=='HK'||!str_starts_with($root,getenv('RUNNER_TEMP').DIRECTORY_SEPARATOR))exit(2);
if($root!==$base){
foreach(['config.php','install.lock'] as $f){if(!copy(dirname($base).'/'.$f,dirname($root).'/'.$f))throw new RuntimeException('fixture identity copy');}
if(!copy($base.'/.sokna-installation.json',$root.'/.sokna-installation.json'))throw new RuntimeException('fixture binding');
}else{
 require_once $root.'/bootstrap.php';require_once $root.'/src/Setup/BrowserSetupService.php';
 $setup=new \Sokna\Local\Setup\BrowserSetupService(dirname($root),$root);
 $binding=json_decode((string)file_get_contents($root.'/.sokna-installation.json'),true,512,JSON_THROW_ON_ERROR);
 if(($binding['web_version']??'')!==trim((string)file_get_contents($root.'/VERSION.txt'))||!is_file(dirname($root).'/config.php')||!is_file(dirname($root).'/install.lock'))throw new RuntimeException('actual target installation binding absent or stale');
}
$pdo=new PDO('mysql:host=127.0.0.1;port=3306;dbname=sokna_c21_notification;charset=utf8mb4','root',getenv('QA_DB_PASSWORD'),[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
require_once $root.'/bootstrap.php';
$admin=(int)$pdo->query("SELECT id FROM users WHERE username='c21-fixture-admin'")->fetchColumn();if(!$admin)throw new RuntimeException('admin missing');
$cat=$pdo->query('SELECT category_key FROM inventory_categories ORDER BY category_key LIMIT 1')->fetchColumn();
$pdo->prepare("INSERT INTO inventory_items(item_code,name,category,base_unit) VALUES('C22-REPORT-ITEM','C22 Test Item',?,'count')")->execute([$cat]);$item=(int)$pdo->lastInsertId();
$pdo->prepare("INSERT INTO inventory_supply_needs(inventory_item_id,item_name_snapshot,base_unit,requested_quantity_base,status) VALUES(?,'C22 Test Item','count',30,'closed')")->execute([$item]);$need=(int)$pdo->lastInsertId();
$day=(new DateTimeImmutable('now',new DateTimeZone('Asia/Tehran')))->format('Y-m-d');$rows=[];
foreach([[0,'baseline',null,null],[1,'increase',50,500],[2,'decrease',-20,-300]] as [$n,$dir,$pct,$impact]){
 $when=$day.' 08:0'.$n.':00';$cost=[100,150,120][$n];
 $pdo->prepare("INSERT INTO inventory_movements(inventory_item_id,movement_type,quantity_base,base_unit,cost_status,actor_user_id,occurred_at) VALUES(?,'purchase_receive',10,'count','known',?,?)")->execute([$item,$admin,$when]);$move=(int)$pdo->lastInsertId();
 $pdo->prepare("INSERT INTO inventory_supply_receipts(supply_need_id,inventory_item_id,requested_quantity_snapshot,received_quantity_base,total_cost,supplier,request_token,movement_id,actor_user_id,received_at) VALUES(?,?,10,10,?,'C22 Synthetic Supplier',?,?,?,?)")->execute([$need,$item,10*$cost,bin2hex(random_bytes(16)),$move,$admin,$when]);$receipt=(int)$pdo->lastInsertId();
 $pdo->prepare("INSERT INTO inventory_purchase_price_events(receipt_id,inventory_item_id,item_name_snapshot,category_key_snapshot,category_name_snapshot,movement_id,supplier,base_unit,received_quantity_base,raw_total_cost,normalized_unit_cost,last_unit_cost,delta_last_percent,impact_vs_last,direction,comparison_status,purchase_occurred_at,actor_user_id) VALUES(?,?,'C22 Test Item',?,'C22 Category',?,'C22 Synthetic Supplier','count',10,?,?,?,?,?,?,?, ?,?)")->execute([$receipt,$item,$cat,$move,$cost*10,$cost,$n?[100,100,150][$n]:null,$pct,$impact,$dir,$n?'compared':'baseline',$when,$admin]);
 $rows[]=['id'=>(int)$pdo->lastInsertId(),'receipt'=>$receipt,'direction'=>$dir,'percent'=>$pct,'impact'=>$impact];
}
$pdo->prepare("INSERT INTO users(username,password_hash,display_name,role,active) VALUES('c22-report-reader',?,'C22 Restricted Reader','operator',1)")->execute([password_hash('synthetic-qa-admin-not-real',PASSWORD_DEFAULT)]);$reader=(int)$pdo->lastInsertId();$pdo->prepare("INSERT INTO user_capabilities(user_id,capability,enabled) VALUES(?,'shift_supervision',1)")->execute([$reader]);
file_put_contents($out.'/report-seed.json',json_encode(['day'=>$day,'rows'=>$rows,'item'=>$item],JSON_THROW_ON_ERROR));echo "PASS C22 isolated real SQL purchase history seed\n";
