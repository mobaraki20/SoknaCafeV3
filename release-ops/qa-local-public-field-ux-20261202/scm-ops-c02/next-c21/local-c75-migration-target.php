<?php
declare(strict_types=1);
if(getenv('GITHUB_ACTIONS')!=='true'||getenv('SOKNA_QA_DISPOSABLE')!=='YES')exit(2);
$root=$argv[1];$origin=(int)$argv[2];$old=json_decode(file_get_contents($argv[3]),true,512,JSON_THROW_ON_ERROR);
require $root.'/Web/bootstrap.php';$cfg=require $root.'/config.php';
$core=sokna_local_bootstrap($cfg);$pdo=$core->database();
function need(bool $ok,string $why):void{if(!$ok)throw new RuntimeException($why);}
function same(array $a,array $b):bool {if(count($a)!==count($b))return false;foreach($a as $i=>$row){foreach($row as $k=>$v){if(!array_key_exists($k,$b[$i])||$b[$i][$k]!==$v)return false;}}return true;}
function digestTables(PDO $pdo,array $tables):string{$d=[];foreach($tables as $t)$d[$t]=$pdo->query("SELECT * FROM {$t} ORDER BY id")->fetchAll(PDO::FETCH_ASSOC);return hash('sha256',json_encode($d,JSON_THROW_ON_ERROR));}
$before=$pdo->query('SELECT version FROM schema_migrations ORDER BY version')->fetchAll(PDO::FETCH_COLUMN);
need(count($before)===$origin&&$before===$old['ledger'],'PRE_MIGRATION_LEDGER');
$applied=$core->migrations()->migrate();
$after=$pdo->query('SELECT version FROM schema_migrations ORDER BY version')->fetchAll(PDO::FETCH_COLUMN);
need(count($after)===100&&array_slice($after,0,$origin)===$before&&$applied===array_slice($after,$origin),'MIGRATION_FORWARD_ONLY');
need(end($applied)==='0100_staff_consumption_corrections','MIGRATION_0100');
need($core->migrations()->migrate()===[],'MIGRATION_IDEMPOTENT');
foreach($old['snapshot'] as $t=>$rows){
 need(preg_match('/^[a-z_]+$/D',$t)===1,'TABLE');
 $current=$pdo->query("SELECT * FROM {$t} ORDER BY id")->fetchAll(PDO::FETCH_ASSOC);
 need(same($rows,$current),'HISTORICAL_ROWS_CHANGED_'.$t);
}
need((int)$pdo->query("SELECT COUNT(*) FROM staff_benefit_policy_rules WHERE daily_quantity_limit IS NOT NULL OR requires_rule_id IS NOT NULL")->fetchColumn()===0,'LEGACY_DEFAULTS');
$actor=$pdo->query("SELECT id,role FROM users WHERE username='c69-owner'")->fetch(PDO::FETCH_ASSOC);
$p=(int)$old['person'];
$account=$core->staffAccountService()->account($p,$actor);
need((int)$account['balance']===170000&&count($account['history'])===2,'ACCOUNT_PRESERVED');
$report=$core->staffConsumptionReports()->report(['from'=>$old['day'],'to'=>$old['day'],'personnel_id'=>$p],$actor);
need((int)$report['summary']['document_count']===3&&(int)$report['summary']['payable_amount']===170000,'REPORT_PRESERVED');
foreach(['FREE'=>0,'PERCENT'=>70000,'FULL'=>100000] as $label=>$amount){
 $d=['items'=>[['id'=>$old['items'][$label],'quantity'=>1]],'occurred_at'=>$old['day'].' 13:00:00','request_token'=>'c75-post-migration-'.$label];
 $q=$core->staffConsumptionWorkspace()->quoteForPersonnel($p,$d,$actor)['quote'];
 need($q['payable_amount']===$amount,'LEGACY_RULE_SEMANTICS_'.$label);
}
$tables=['staff_consumptions','staff_consumption_lines','orders','order_items','inventory_movements','inventory_order_events','print_jobs'];
$fkRows=$pdo->query("SELECT CONSTRAINT_NAME,UPDATE_RULE,DELETE_RULE FROM information_schema.REFERENTIAL_CONSTRAINTS WHERE CONSTRAINT_SCHEMA=DATABASE() AND CONSTRAINT_NAME LIKE 'fk_sc100_%'")->fetchAll(PDO::FETCH_ASSOC);
$fk=[];foreach($fkRows as $row)$fk[$row['CONSTRAINT_NAME']]=[$row['UPDATE_RULE'],$row['DELETE_RULE']];
need(count($fk)===4,'MIGRATION_0100_FK_COUNT');
need(($fk['fk_sc100_document']??[])===['CASCADE','RESTRICT'],'MIGRATION_0100_DOCUMENT_FK');
need(($fk['fk_sc100_previous']??[])===['CASCADE','RESTRICT'],'MIGRATION_0100_PREVIOUS_FK');
need(($fk['fk_sc100_ledger']??[])===['RESTRICT','RESTRICT'],'MIGRATION_0100_LEDGER_FK');
need(($fk['fk_sc100_actor']??[])===['CASCADE','RESTRICT'],'MIGRATION_0100_ACTOR_FK');
need((int)$pdo->query("SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='staff_consumption_corrections'")->fetchColumn()===1,'MIGRATION_0100_TABLE');
need((int)$pdo->query('SELECT COUNT(*) FROM staff_consumption_corrections')->fetchColumn()===0,'MIGRATION_0100_EMPTY_ON_UPGRADE');
$full=(int)$pdo->query("SELECT id FROM staff_consumptions WHERE consumer_personnel_id=".$p." AND payable_amount=100000 ORDER BY id LIMIT 1")->fetchColumn();
need($full>0,'HISTORICAL_FULL_CONSUMPTION_FOUND');
$pdo->beginTransaction();
$insert=$pdo->prepare("INSERT INTO staff_consumption_corrections(consumption_id,previous_correction_id,ledger_entry_id,actor_user_id,request_id,disposition,previous_payable_amount,corrected_payable_amount,amount_delta,reason,occurred_at) VALUES(?,NULL,NULL,?,?,'consumed',100000,100000,0,'migration FK restriction probe',NOW())");
$insert->execute([$full,(int)$actor['id'],'c75-fk-probe-'.$origin]);
$blocked=false;
try{$del=$pdo->prepare('DELETE FROM staff_consumptions WHERE id=?');$del->execute([$full]);}
catch(PDOException $e){$blocked=(int)($e->errorInfo[1]??0)===1451;}
$pdo->rollBack();
need($blocked,'MIGRATION_0100_DOCUMENT_DELETE_RESTRICT');
$physicalBeforeCorrection=digestTables($pdo,$tables);
$ledgerBefore=$pdo->query("SELECT * FROM staff_account_ledger WHERE personnel_id=".$p." ORDER BY id")->fetchAll(PDO::FETCH_ASSOC);
$args=['personnel_id'=>$p,'consumption_id'=>$full,'corrected_payable_amount'=>90000,'expected_correction_id'=>0,'request_id'=>'c75-migration-correction-'.$origin,'disposition'=>'consumed','reason'=>'C75 migration 0100 historical correction','confirm_same_items_no_stock_return'=>true];
$correct=$core->staffConsumptionPosting()->correctConsumed($args,$actor);
need(($correct['amount_delta']??null)===-10000&&($correct['ledger_entry_id']??null)!==null,'MIGRATION_0100_HISTORICAL_CORRECTION');
$balanceAfter=$core->staffAccountService()->account($p,$actor);
need((int)$balanceAfter['balance']===160000,'MIGRATION_0100_CORRECTED_ACCOUNT_BALANCE');
need(digestTables($pdo,$tables)===$physicalBeforeCorrection,'MIGRATION_0100_PHYSICAL_DOCUMENTS_UNCHANGED');
$ledgerAfter=$pdo->query("SELECT * FROM staff_account_ledger WHERE personnel_id=".$p." ORDER BY id")->fetchAll(PDO::FETCH_ASSOC);
need(count($ledgerAfter)===count($ledgerBefore)+1,'MIGRATION_0100_APPEND_ONLY_LEDGER');
need(same($ledgerBefore,array_slice($ledgerAfter,0,count($ledgerBefore))),'MIGRATION_0100_PRIOR_LEDGER_PRESERVED');
$history=$core->staffConsumptionWorkspace()->corrections($full,$actor)['rows'];
need(count($history)===1&&(int)$history[0]['id']===(int)$correct['correction_id'],'MIGRATION_0100_CORRECTION_HISTORY');
$doc=$core->reporting()->historicalStaffConsumption($full)['document'];
need($doc['payable_amount']===100000&&$doc['corrected_payable_amount']===90000,'MIGRATION_0100_HISTORICAL_DOCUMENT_REPORT');
$reportAfter=$core->staffConsumptionReports()->report(['from'=>$old['day'],'to'=>$old['day'],'personnel_id'=>$p],$actor);
need((int)$reportAfter['summary']['payable_amount']===170000&&(int)$reportAfter['summary']['corrected_payable_amount']===160000,'MIGRATION_0100_REPORT_RECONCILIATION');
$all=$pdo->query('SELECT * FROM staff_consumption_corrections ORDER BY id')->fetchAll(PDO::FETCH_ASSOC);
$retry=$core->staffConsumptionPosting()->correctConsumed($args,$actor);
need(($retry['idempotent']??false)===true&&(int)$retry['correction_id']===(int)$correct['correction_id'],'MIGRATION_0100_RETRY_IDEMPOTENT');
need(same($all,$pdo->query('SELECT * FROM staff_consumption_corrections ORDER BY id')->fetchAll(PDO::FETCH_ASSOC)),'MIGRATION_0100_RETRY_NO_MUTATION');
$bad=$args;$bad['corrected_payable_amount']=80000;$bad['request_id']='c75-migration-stale-'.$origin;
$stale=false;
try{$core->staffConsumptionPosting()->correctConsumed($bad,$actor);}
catch(Throwable $e){$stale=($e->errorCode??'')==='staff_consumption_correction_changed';}
need($stale,'MIGRATION_0100_STALE_REVISION_REJECTED');
$receipt=['status'=>'PASS_C75_MIGRATION_0100_HISTORICAL_DATA_AND_CORRECTION','origin_migration_count'=>$origin,'target_migration_count'=>100,'applied_migrations'=>$applied,'historical_tables_preserved'=>array_keys($old['snapshot']),'prior_ledger_rows_preserved'=>true,'idempotent'=>true,'legacy_rule_null_defaults'=>true,'legacy_rule_quote_preserved'=>true,'foreign_keys'=>$fk,'document_delete_restricted'=>true,'historical_correction_posted'=>true,'original_documents_inventory_print_unchanged'=>true,'account_balance_after_correction'=>(int)$balanceAfter['balance'],'correction_retry_idempotent'=>true,'stale_revision_rejected'=>true,'production_authorized'=>false];
echo json_encode($receipt,JSON_THROW_ON_ERROR);
