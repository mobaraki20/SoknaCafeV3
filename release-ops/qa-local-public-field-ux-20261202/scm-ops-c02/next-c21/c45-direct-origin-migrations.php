<?php
declare(strict_types=1);
// Only a disposable database fixture. No admission override, Windows action or live host.
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES'||getenv('RUNNER_ENVIRONMENT')!=='github-hosted'||getenv('QA_DB_PASSWORD')!=='synthetic-cp116-ci-only')exit(2);
[$_, $target,$config]=$argv;
$cfg=require $config;
if(($cfg['db']['host']??null)!=='127.0.0.1'||($cfg['db']['name']??null)!=='sokna_c21_notification')exit(3);
require $target.'/bootstrap.php';
$p=\Sokna\Local\Core\Database::connect(\Sokna\Local\Core\Config::fromArray($cfg));
$checks=[];function ck($v,$n){global $checks;if(!$v)throw new RuntimeException($n);$checks[$n]=true;}
$m=new \Sokna\Local\Core\Migrations($p,$target.'/database/migrations');
$history=$m->appliedVersions();
ck(count($history)===94&&str_starts_with(end($history),'0094_'),'historical_94_ledger');
$ledger=$p->query('SELECT * FROM schema_migrations ORDER BY version')->fetchAll(PDO::FETCH_ASSOC);
$uid=(int)$p->query("SELECT id FROM users WHERE username='c21-fixture-admin'")->fetchColumn();
ck($uid>0,'synthetic_admin_exists');
$tables=$p->query('SELECT id FROM cafe_tables ORDER BY id LIMIT 2')->fetchAll(PDO::FETCH_COLUMN);
$period=(int)$p->query('SELECT id FROM financial_periods ORDER BY id LIMIT 1')->fetchColumn();
ck(count($tables)===2,'setup_two_tables_exist');
if($period===0){
 $p->prepare("INSERT INTO financial_periods(title,start_date,end_date,opened_by_user_id) VALUES('Synthetic C45','2026-12-01','2026-12-31',?)")->execute([$uid]);
 $period=(int)$p->lastInsertId();
}
ck($period>0,'synthetic_fixture_period_ready');
$ids=[];
foreach($tables as $i=>$tid){
 $p->prepare("INSERT INTO table_sessions(public_token,table_id,opened_by_user_id,business_date,business_shift_key,business_shift_label,business_cutoff_snapshot) VALUES(?,?,?,'2026-12-11','qa','QA','00:00')")->execute(['qa-c45-session-'.$i,(int)$tid,$uid]);
 $sid=(int)$p->lastInsertId();$ids[]=$sid;
 $p->prepare("INSERT INTO accommodation_transfers(session_id,financial_period_id,external_order_id,reservation_code,guest_name_snapshot,room_name_snapshot,amount,invoice_number,invoice_snapshot_json,account_signature,payload_hash,status,operator_user_id,resolved_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)")->execute([$sid,$period,'qa-c45-legacy-'.$i,'QA-R'.$i,'Synthetic','QA',100+$i,'QA-INVOICE-'.$i,'{}',str_repeat('a',64),str_repeat('b',64),$i===0?'pending':'posted',$uid,$i===0?null:'2026-12-11 00:00:00']);
}
$h=hash('sha256','https://endpoint.invalid/c45-migration');
$p->prepare("INSERT INTO notification_push_endpoint_owners(endpoint_hash,user_id,endpoint_url,last_seen_at) VALUES(?,?,?,NOW())")->execute([$h,$uid,'https://endpoint.invalid/c45-migration']);
$cols=[];$tables=$p->query("SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_TYPE='BASE TABLE' ORDER BY TABLE_NAME")->fetchAll(PDO::FETCH_COLUMN);
function ident($x){if(!preg_match('/^[a-zA-Z0-9_]+$/D',$x))throw new RuntimeException('unexpected_identifier');return chr(96).$x.chr(96);}
foreach($tables as $t){
 if(in_array($t,['schema_migrations','schema_migration_statements'],true))continue;
 $names=$p->query('SHOW COLUMNS FROM '.ident($t))->fetchAll(PDO::FETCH_COLUMN);
 // 0096 backfills generation, which may naturally update this audit timestamp.
 if($t==='notification_push_endpoint_owners')$names=array_values(array_diff($names,['updated_at']));
 $cols[$t]=$names;
}
function snap(PDO $p,array $cols):array{
 $rows=0;$s=[];$columnDigests=[];$counts=[];
 foreach($cols as $t=>$names){
  $fields=implode(',',array_map('ident',$names));
  $v=$p->query('SELECT '.$fields.' FROM '.ident($t))->fetchAll(PDO::FETCH_ASSOC);
  $rows+=count($v);$counts[$t]=count($v);
  foreach($names as $n){$values=array_map(fn($row)=>serialize($row[$n]),$v);sort($values,SORT_STRING);$columnDigests[$t][$n]=hash('sha256',serialize($values));}
  $v=array_map('serialize',$v);sort($v,SORT_STRING);$s[$t]=hash('sha256',serialize($v));
 }
 return ['digests'=>$s,'rows'=>$rows,'columns'=>$columnDigests,'counts'=>$counts];
}
// Historical 0053 and 0062 triggers generate report invalidations for each 0095 backfill.
// Validate these tables separately, including exact preservation of all prior outbox rows.
$projectionCols=array_intersect_key($cols,array_flip(['public_projection_outbox','public_projection_model_targets']));
ck(count($projectionCols)===2,'projection_tables_present');
$cols=array_diff_key($cols,$projectionCols);
$oldOutbox=$p->query('SELECT * FROM public_projection_outbox ORDER BY sequence_id')->fetchAll(PDO::FETCH_ASSOC);
$oldTargets=$p->query('SELECT * FROM public_projection_model_targets ORDER BY model_key')->fetchAll(PDO::FETCH_ASSOC);
$before=snap($p,$cols);
ck(count($cols)>100&&$before['rows']>100,'nonempty_actual_fixture_snapshot');
$added=$m->migrate();
ck($added===['0095_accommodation_itemized_transfers','0096_notification_endpoint_generation','0097_notification_legacy_registration_generation'],'three_real_migrations_applied');
ck($m->appliedVersions()===array_merge($history,$added),'all_historical_versions_preserved');
$afterLedger=$p->query('SELECT * FROM schema_migrations ORDER BY version')->fetchAll(PDO::FETCH_ASSOC);
ck(array_slice($afterLedger,0,94)===$ledger,'historical_ledger_rows_identical');
ck((int)$p->query("SELECT COUNT(*) FROM schema_migration_statements WHERE state<>'applied'")->fetchColumn()===0,'no_pending_migration_statements');
$after=snap($p,$cols);
if($after!==$before){
 $delta=[];
 foreach($before['digests'] as $t=>$digest)if($after['digests'][$t]!==$digest){
  $changed=[];foreach($before['columns'][$t] as $n=>$h)if($after['columns'][$t][$n]!==$h)$changed[]=$n;
  $delta[]=['table'=>$t,'columns'=>$changed,'before_count'=>$before['counts'][$t],'after_count'=>$after['counts'][$t]];
 }
 echo json_encode(['status'=>'FAIL_PRESERVATION','checks'=>$checks,'historical_count'=>94,'target_count'=>97,'changed'=>$delta,'production_authorized'=>false],JSON_THROW_ON_ERROR);
 exit;
}
ck(true,'all_existing_business_columns_and_rows_preserved');
$newOutbox=$p->query('SELECT * FROM public_projection_outbox ORDER BY sequence_id')->fetchAll(PDO::FETCH_ASSOC);
ck(count($newOutbox)===count($oldOutbox)+2&&array_slice($newOutbox,0,count($oldOutbox))===$oldOutbox,'projection_outbox_old_rows_exact_plus_two');
$events=array_slice($newOutbox,count($oldOutbox));
foreach($events as $event)ck($event['event_type']==='accommodation_transfers.update'&&$event['aggregate_type']==='accommodation_transfers'&&$event['aggregate_id']==='*'&&$event['model_keys']==='reports'&&$event['delivered_at']===null&&(int)$event['attempt_count']===0,'expected_report_invalidation_only');
$newTargets=$p->query('SELECT * FROM public_projection_model_targets ORDER BY model_key')->fetchAll(PDO::FETCH_ASSOC);
ck(count($oldTargets)===count($newTargets),'projection_target_count_preserved');
$reportTargetSeen=false;
foreach($oldTargets as $i=>$row){
 $after=$newTargets[$i];ck($row['model_key']===$after['model_key'],'projection_target_identity_preserved');
 if($row['model_key']==='reports'){
  ck((int)$after['last_sequence']===(int)end($events)['sequence_id']&&(int)$after['last_sequence']>(int)$row['last_sequence'],'report_watermark_advanced_to_last_invalidation');
  $reportTargetSeen=true;
 }else ck($after===$row,'other_model_targets_identical');
}
ck($reportTargetSeen,'reports_target_present');
$projectionAfter=snap($p,$projectionCols);
$q=$p->query("SELECT session_id,allocation_mode,active_session_guard,prepare_request_id FROM accommodation_transfers WHERE external_order_id LIKE 'qa-c45-legacy-%' ORDER BY external_order_id")->fetchAll(PDO::FETCH_ASSOC);
ck(count($q)===2&&$q[0]['allocation_mode']==='legacy_full'&&$q[1]['allocation_mode']==='legacy_full'&&(int)$q[0]['active_session_guard']===$ids[0]&&$q[1]['active_session_guard']===null&&$q[0]['prepare_request_id']===null&&$q[1]['prepare_request_id']===null,'legacy_open_and_resolved_transfer_backfill');
$q=$p->prepare('SELECT generation FROM notification_push_endpoint_owners WHERE endpoint_hash=? AND user_id=?');$q->execute([$h,$uid]);$generation=$q->fetchColumn();
ck(is_string($generation)&&preg_match('/^[a-f0-9]{32}$/D',$generation),'legacy_endpoint_generation_backfilled');
ck($m->migrate()===[]&&snap($p,$cols)===$before&&snap($p,$projectionCols)===$projectionAfter,'retry_idempotent_no_data_change');
echo json_encode(['status'=>'PASS_DIRECT_SOURCE_MIGRATION','checks'=>$checks,'historical_count'=>94,'target_count'=>97,'existing_tables_compared'=>count($cols)+count($projectionCols),'projection_outbox_prior_rows'=>count($oldOutbox),'expected_report_invalidations'=>2,'projection_target_count'=>count($oldTargets),'rows_compared'=>$before['rows'],'synthetic_legacy_transfers'=>2,'synthetic_endpoint_owner'=>1,'owner_updated_at_excluded'=>true,'php_version'=>PHP_VERSION,'database_version'=>$p->query('SELECT VERSION()')->fetchColumn(),'production_authorized'=>false],JSON_THROW_ON_ERROR);
