<?php
declare(strict_types=1);
if(getenv('GITHUB_ACTIONS')!=='true'||getenv('SOKNA_QA_DISPOSABLE')!=='YES')exit(2);
$root=$argv[1];$origin=(int)$argv[2];$old=json_decode(file_get_contents($argv[3]),true,512,JSON_THROW_ON_ERROR);
require $root.'/Web/bootstrap.php';$cfg=require $root.'/config.php';
$core=sokna_local_bootstrap($cfg);$pdo=$core->database();
function need(bool $ok,string $why):void{if(!$ok)throw new RuntimeException($why);}
function same(array $a,array $b):bool {if(count($a)!==count($b))return false;foreach($a as $i=>$row){foreach($row as $k=>$v){if(!array_key_exists($k,$b[$i])||$b[$i][$k]!==$v)return false;}}return true;}
$before=$pdo->query('SELECT version FROM schema_migrations ORDER BY version')->fetchAll(PDO::FETCH_COLUMN);
need(count($before)===$origin&&$before===$old['ledger'],'PRE_MIGRATION_LEDGER');
$applied=$core->migrations()->migrate();
$after=$pdo->query('SELECT version FROM schema_migrations ORDER BY version')->fetchAll(PDO::FETCH_COLUMN);
need(count($after)===99&&array_slice($after,0,$origin)===$before&&$applied===array_slice($after,$origin),'MIGRATION_FORWARD_ONLY');
need(end($applied)==='0099_staff_daily_benefit_rules','MIGRATION_0099');
need($core->migrations()->migrate()===[],'MIGRATION_IDEMPOTENT');
foreach($old['snapshot'] as $t=>$rows){
 need(preg_match('/^[a-z_]+$/D',$t)===1,'TABLE');
 $current=$pdo->query("SELECT * FROM `$t` ORDER BY id")->fetchAll(PDO::FETCH_ASSOC);
 need(same($rows,$current),'HISTORICAL_ROWS_CHANGED_'.$t);
}
need((int)$pdo->query("SELECT COUNT(*) FROM staff_benefit_policy_rules WHERE daily_quantity_limit IS NOT NULL OR requires_rule_id IS NOT NULL")->fetchColumn()===0,'LEGACY_DEFAULTS');
$actor=$pdo->query("SELECT id,role FROM users WHERE username='c69-owner'")->fetch(PDO::FETCH_ASSOC);
$p=(int)$old['person'];$account=$core->staffAccountService()->account($p,$actor);need((int)$account['balance']===170000&&count($account['history'])===2,'ACCOUNT_PRESERVED');
$report=$core->staffConsumptionReports()->report(['from'=>$old['day'],'to'=>$old['day'],'personnel_id'=>$p],$actor);
need((int)$report['summary']['document_count']===3&&(int)$report['summary']['payable_amount']===170000,'REPORT_PRESERVED');
foreach(['FREE'=>0,'PERCENT'=>70000,'FULL'=>100000] as $label=>$amount){$d=['items'=>[['id'=>$old['items'][$label],'quantity'=>1]],'occurred_at'=>$old['day'].' 13:00:00','request_token'=>'c71-post-migration-'.$label];$q=$core->staffConsumptionWorkspace()->quoteForPersonnel($p,$d,$actor)['quote'];need($q['payable_amount']===$amount,'LEGACY_RULE_SEMANTICS_'.$label);}
echo json_encode(['status'=>'PASS_DIRECT_MIGRATION_ENGINE_HISTORICAL_STAFF_DATA','origin_migration_count'=>$origin,'target_migration_count'=>count($after),'applied'=>$applied,'historical_tables_preserved'=>array_keys($old['snapshot']),'ledger_history_preserved'=>true,'idempotent'=>true,'legacy_rule_null_defaults'=>true,'legacy_rule_quote_preserved'=>true,'account_and_report_preserved'=>true,'installer_update_tested'=>false,'production_authorized'=>false],JSON_THROW_ON_ERROR);
