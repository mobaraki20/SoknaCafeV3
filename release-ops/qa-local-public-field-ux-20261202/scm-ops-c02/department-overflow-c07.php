<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES'||getenv('GITHUB_ACTIONS')!=='true')exit(2);
$root=realpath($argv[1]);$work=dirname($root);if(!is_file($work.'/.disposable-gate'))exit(3);
require $root.'/bootstrap.php';$c=sokna_local_bootstrap(require $work.'/config.php');$p=$c->database();
$f=json_decode(file_get_contents($work.'/department-reference.json'),true,512,JSON_THROW_ON_ERROR);
$p->exec("UPDATE order_items i JOIN orders o ON o.id=i.order_id SET i.preparation_station=CONCAT('qa-legacy-',i.id) WHERE o.client_token LIKE 'c07-dense-order-%'");
try{\Sokna\Local\Domain\Reporting\PublicDepartmentSalesSnapshot::build($p,$f['to']);throw new RuntimeException('overflow was not rejected');}
catch(\OverflowException $e){if($e->getMessage()!=='department archive exceeds bound')throw $e;echo "PASS raw SQL group overflow fails closed\n";}
