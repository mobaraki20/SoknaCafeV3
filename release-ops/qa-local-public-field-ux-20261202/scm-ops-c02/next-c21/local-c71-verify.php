<?php
declare(strict_types=1);
if(getenv('GITHUB_ACTIONS')!=='true'||getenv('SOKNA_QA_DISPOSABLE')!=='YES')exit(2);
$root=$argv[1];$f=json_decode(file_get_contents($argv[2].'/facts.json'),true,512,JSON_THROW_ON_ERROR);require $root.'/Web/bootstrap.php';$core=sokna_local_bootstrap(require $root.'/config.php');$pdo=$core->database();$actor=$pdo->query("SELECT id,role FROM users WHERE username='c69-owner'")->fetch(PDO::FETCH_ASSOC);
function need($v,$code){if(!$v)throw new RuntimeException($code);}
$person=(int)$f['race'];$q=$pdo->prepare("SELECT COUNT(*) n,COALESCE(SUM(payable_amount),0) p,COALESCE(SUM(benefit_amount),0) b FROM staff_consumptions WHERE consumer_personnel_id=?");$q->execute([$person]);$r=$q->fetch(PDO::FETCH_ASSOC);
need((int)$r['n']===1&&(int)$r['p']===0&&(int)$r['b']===100000,'RACE_EXACTLY_ONE_FREE');
$next=(new DateTimeImmutable($f['day']))->modify('+1 day')->format('Y-m-d');
$before=$next.' 03:59:59';$after=$next.' 04:00:00';
need($core->businessClock()->assignment($before)['business_date']===$f['day']&&$core->businessClock()->assignment($after)['business_date']===$next,'ACTUAL_CUTOFF');
function quoteAt($core,$actor,$f,$person,$at){return $core->staffConsumptionWorkspace()->quoteForPersonnel($person,['items'=>[['id'=>$f['items']['FREE'],'quantity'=>1]],'occurred_at'=>$at],$actor)['quote'];}
need(quoteAt($core,$actor,$f,$person,$before)['payable_amount']===80000&&quoteAt($core,$actor,$f,$person,$after)['payable_amount']===0,'QUOTA_AT_CUTOFF');
// Financial reversal is not consumption cancellation. Verify this boundary,
// leaving actual stock/consumption cancellation as a separate unresolved path.
$p=(int)$f['person'];$q=$pdo->prepare("SELECT id FROM staff_account_ledger WHERE personnel_id=? AND entry_type='charge' ORDER BY id LIMIT 1");$q->execute([$p]);$charge=(int)$q->fetchColumn();need($charge>0,'CHARGE_MISSING');
$old=$core->staffAccountService()->account($p,$actor);$rev=$core->staffAccountService()->reverse(['entry_id'=>$charge,'reason'=>'C71 disposable financial correction','request_id'=>'c71-financial-reversal-1'],$actor);
$again=$core->staffAccountService()->reverse(['entry_id'=>$charge,'reason'=>'C71 disposable financial correction','request_id'=>'c71-financial-reversal-1'],$actor);
$new=$core->staffAccountService()->account($p,$actor);
need((int)$old['balance']-(int)$new['balance']===80000,'REVERSAL_BALANCE');
need((int)$rev['id']===(int)$again['id'],'REVERSAL_IDEMPOTENT');
need(quoteAt($core,$actor,$f,$p,$f['day'].' 12:00:00')['payable_amount']===100000,'FINANCIAL_REVERSAL_DOES_NOT_RESTORE_CONSUMPTION_QUOTA');
echo json_encode(['race_single_document'=>true,'cutoff_day_boundary'=>true,'financial_reversal_idempotent'=>true,'financial_reversal_does_not_restore_quota'=>true,'consumption_cancellation_tested'=>false],JSON_THROW_ON_ERROR);
