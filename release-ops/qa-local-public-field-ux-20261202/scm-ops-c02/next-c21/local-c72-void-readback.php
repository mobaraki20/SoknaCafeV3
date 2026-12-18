<?php
declare(strict_types=1);
if(getenv('GITHUB_ACTIONS')!=='true'||getenv('SOKNA_QA_DISPOSABLE')!=='YES')exit(2);
$root=$argv[1];$id=(int)$argv[2];$person=(int)$argv[3];$stock=(int)$argv[4];require $root.'/Web/bootstrap.php';$core=sokna_local_bootstrap(require $root.'/config.php');$pdo=$core->database();
$actor=$pdo->query("SELECT id,role FROM users WHERE username='c69-owner'")->fetch(PDO::FETCH_ASSOC);
$row=$pdo->query("SELECT sc.status,o.status order_status FROM staff_consumptions sc JOIN orders o ON o.id=sc.order_id WHERE sc.id=$id AND sc.consumer_personnel_id=$person")->fetch(PDO::FETCH_ASSOC);
if($row!==['status'=>'reversed','order_status'=>'cancelled']||(int)$core->staffAccountService()->account($person,$actor)['balance']!==0||(int)$pdo->query("SELECT SUM(quantity_base) FROM inventory_movements WHERE inventory_item_id=$stock")->fetchColumn()!==18)throw new RuntimeException('BROWSER_VOID_READBACK');
echo json_encode(['document_reversed'=>true,'order_cancelled'=>true,'balance_zero'=>true,'stock_18'=>true],JSON_THROW_ON_ERROR);
