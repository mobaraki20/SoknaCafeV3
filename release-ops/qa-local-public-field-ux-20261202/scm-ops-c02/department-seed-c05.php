<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES')exit(2);
$root=realpath($argv[1]);require $root.'/bootstrap.php';$cfg=require dirname($root).'/config.php';
$c=sokna_local_bootstrap($cfg);$p=$c->database();$f=json_decode(file_get_contents(dirname($root).'/c05-finance.json'),true);
$actor=$p->query("SELECT id,role FROM users WHERE username='qa-target'")->fetch(PDO::FETCH_ASSOC);
$sid=$f['session'];$line=$f['line'];$day=$f['day'];$from=(new DateTimeImmutable($day))->modify('-59 days')->format('Y-m-d');
$p->prepare("UPDATE order_items SET tax_policy_snapshot='inherit_default',tax_rate_bps_snapshot=1000 WHERE id=?")->execute([$line]);
$settle=$c->settlements();$a=$settle->account($sid);
$x=['session_id'=>$sid,'expected_session_id'=>$sid,'expected_signature'=>$a['signature'],'expected_remaining_total'=>$a['remaining_total'],'mode'=>'itemized','selection'=>[['order_item_id'=>$line,'quantity'=>2]],'destination'=>'subscriber','subscriber_id'=>$f['subs'][0],'request_id'=>'c05-report-tax','print_receipt'=>false];
$r=$settle->settle($x,$actor,false,true);
if((int)$r['settlement_id']<1)throw new RuntimeException('actual settle');
$local=$c->reporting()->departmentSalesReport($from,$day,[]);
if($local['totals']['tax']<=0)throw new RuntimeException('positive tax absent');
$one=$c->reporting()->departmentSalesReport($from,$day,['hot_bar','kitchen']);
$snapshot=\Sokna\Local\Domain\Reporting\PublicDepartmentSalesSnapshot::build($p,$day);
file_put_contents(dirname($root).'/department-reference.json',json_encode(['from'=>$from,'to'=>$day,'all'=>$local['totals'],'selected'=>$one['totals'],'groups'=>$one['groups'],'archive_rows'=>count($snapshot['daily'])],JSON_THROW_ON_ERROR));
echo "PASS actual mixed positive-tax settlement and Local 60-day reference\n";
