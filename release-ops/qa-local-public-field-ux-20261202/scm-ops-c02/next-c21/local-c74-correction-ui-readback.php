<?php
declare(strict_types=1);
if(getenv('GITHUB_ACTIONS')!=='true'||getenv('SOKNA_QA_DISPOSABLE')!=='YES')exit(2);
$root=$argv[1];require $root.'/Web/bootstrap.php';
$core=sokna_local_bootstrap(require $root.'/config.php');$pdo=$core->database();
$f=json_decode(file_get_contents($root.'/ui-fixture.json'),true,512,JSON_THROW_ON_ERROR);
function need(bool $ok,string $why):void{if(!$ok)throw new RuntimeException($why);}
$actor=$pdo->query("SELECT id,role FROM users WHERE username='c69-owner'")->fetch(PDO::FETCH_ASSOC);
$id=(int)$f['id'];$person=(int)$f['person'];
$q=$pdo->prepare('SELECT * FROM staff_consumption_corrections WHERE consumption_id=?');$q->execute([$id]);$rows=$q->fetchAll(PDO::FETCH_ASSOC);
need(count($rows)===1,'one_actual_browser_correction');
$c=$rows[0];need((int)$c['corrected_payable_amount']===70000&&$c['disposition']==='wasted'&&(int)$c['amount_delta']===-30000,'actual_browser_correction_values');
need((int)$core->staffAccountService()->account($person,$actor)['balance']===70000,'actual_browser_ledger');
$physical=['staff_consumptions','staff_consumption_lines','orders','order_items','inventory_movements','inventory_order_events','print_jobs'];
function digestTables(PDO $pdo,array $tables):string{$d=[];foreach($tables as $t)$d[$t]=$pdo->query("SELECT * FROM ".$t." ORDER BY id")->fetchAll(PDO::FETCH_ASSOC);return hash('sha256',json_encode($d,JSON_THROW_ON_ERROR));}
need(digestTables($pdo,$physical)===$f['physical_digest'],'browser_no_physical_mutation');
// Negative fixture only: model an already-closed period; do not claim a real period-close workflow test.
$q=$pdo->prepare("UPDATE financial_periods SET status='closed',closed_at=NOW(),closed_by_user_id=? WHERE id=(SELECT financial_period_id FROM staff_account_ledger WHERE id=?)");$q->execute([$actor['id'],$c['ledger_entry_id']]);need($q->rowCount()===1,'closed_fixture');
$tables=array_merge($physical,['staff_account_ledger','staff_consumption_corrections','audit_log','financial_periods']);$before=digestTables($pdo,$tables);
try{$core->staffConsumptionPosting()->correctConsumed(['personnel_id'=>$person,'consumption_id'=>$id,'corrected_payable_amount'=>60000,'expected_correction_id'=>(int)$c['id'],'request_id'=>'c74-closed-period-correction','disposition'=>'wasted','reason'=>'disposable closed period refusal','confirm_same_items_no_stock_return'=>true],$actor);throw new RuntimeException('unexpected closed period mutation');}
catch(Throwable $e){need(($e->errorCode??'')==='closed_financial_period','closed_period_refusal');}
need(digestTables($pdo,$tables)===$before&&!$pdo->inTransaction(),'closed_period_rollback');
echo json_encode(['status'=>'PASS','browser_real_correction'=>true,'ledger'=>70000,'original_stock_print_preserved'=>true,'closed_period_guard'=>true,'closed_period_fixture_only'=>true,'closed_period_rollback'=>true],JSON_THROW_ON_ERROR);
