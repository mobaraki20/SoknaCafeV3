<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES'||getenv('QA_DB_PASSWORD')!=='synthetic-cp116-ci-only')exit(2);
$root=realpath($argv[1]);if(!$root||basename($root)!=='local'||!is_file(dirname($root).'/.disposable-gate'))exit(2);
require $root.'/bootstrap.php';
$core=sokna_local_bootstrap(require dirname($root).'/config.php');$pdo=$core->database();
if($pdo->query('SELECT DATABASE()')->fetchColumn()!=='sokna_cp150')exit(2);
$version='0095_accommodation_itemized_transfers';
$mode=$argv[2]??'';
function ck($x,$m){if(!$x)throw new RuntimeException($m);echo "PASS $m\n";}
function digest(PDO $p,string $cols):string{
 return hash('sha256',json_encode([
 $p->query('SELECT '.$cols.' FROM accommodation_transfers ORDER BY id')->fetchAll(PDO::FETCH_ASSOC),
 $p->query('SELECT * FROM settlement_records ORDER BY id')->fetchAll(PDO::FETCH_ASSOC),
 $p->query('SELECT * FROM settlement_record_lines ORDER BY id')->fetchAll(PDO::FETCH_ASSOC),
 $p->query('SELECT * FROM subscriber_ledger ORDER BY id')->fetchAll(PDO::FETCH_ASSOC)
 ],JSON_THROW_ON_ERROR));
}
$proof=dirname($root).'/c07-legacy.json';
if($mode==='seed'){
 ck((int)$pdo->query('SELECT COUNT(*) FROM schema_migrations')->fetchColumn()===94,'actual installed migration 94');
 $cols=implode(',',array_map(fn($x)=>chr(96).$x.chr(96),$pdo->query('SHOW COLUMNS FROM accommodation_transfers')->fetchAll(PDO::FETCH_COLUMN)));
 $q=$pdo->prepare("INSERT INTO accommodation_transfers(session_id,financial_period_id,external_order_id,reservation_code,guest_name_snapshot,room_name_snapshot,amount,invoice_number,invoice_snapshot_json,account_signature,payload_hash,status,attempt_count,suspicious_response,remote_transaction_id,resolved_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)");
 $period=(int)$pdo->query('SELECT financial_period_id FROM settlement_records ORDER BY id LIMIT 1')->fetchColumn();
 $f=json_decode(file_get_contents(dirname($root).'/cp144-fixture.json'),true,512,JSON_THROW_ON_ERROR);
 foreach(['partial','race','lan','empty'] as $i=>$kind){
  $status=['pending','pending','posted','voided'][$i];$id='QA-LEGACY-'.$i;
  $q->execute([$f['hall'][$kind]['session'],$period,$id,'QA-RES-'.$i,'Synthetic','Synthetic room',10001+$i,$id,'{"synthetic":true}',str_repeat('a',64),str_repeat('b',64),$status,$i===0?0:1,$i===1?1:0,$i>=2?'QA-TRX-'.$i:null,$i===3?'2026-01-01 00:00:00':null]);
 }
 file_put_contents($proof,json_encode(['cols'=>$cols,'digest'=>digest($pdo,$cols)],JSON_THROW_ON_ERROR));
 ck(true,'legacy pending unknown posted voided plus existing settlement and subscriber data seeded');
 exit;
}
$baseline=json_decode(file_get_contents($proof),true,512,JSON_THROW_ON_ERROR);
ck(digest($pdo,$baseline['cols'])===$baseline['digest'],'restored original 94 financial rows');
$statements=\Sokna\Local\Core\Migrations::splitStatements(file_get_contents($root.'/database/migrations/'.$version.'.sql'));
ck(count($statements)===5,'migration 0095 has five intended statement boundaries');
$n=(int)$mode;ck($n>=0&&$n<=5,'valid interruption point');
$journal=$pdo->prepare("INSERT INTO schema_migration_statements(version,ordinal_no,statement_sha256,state) VALUES(?,?,?,?)");
for($i=0;$i<$n;$i++){
 $journal->execute([$version,$i+1,hash('sha256',$statements[$i]),'running']);
 $pdo->exec($statements[$i]);
 if($i+1<$n)$pdo->prepare("UPDATE schema_migration_statements SET state='applied',applied_at=NOW() WHERE version=? AND ordinal_no=?")->execute([$version,$i+1]);
}
if($n)ck(!$pdo->inTransaction(),'DDL committed but journal still running at boundary '.$n);
ck($core->migrations()->migrate()===[$version],'actual runner resumes 94 to 95 after boundary '.$n);
ck(digest($pdo,$baseline['cols'])===$baseline['digest'],'legacy and financial rows preserved after boundary '.$n);
ck((int)$pdo->query("SELECT COUNT(*) FROM accommodation_transfers WHERE allocation_mode='legacy_full' AND prepare_request_id IS NULL AND (active_session_guard <=> IF(resolved_at IS NULL,session_id,NULL))")->fetchColumn()===4,'legacy allocation and active guards exact');
ck((int)$pdo->query("SELECT COUNT(*) FROM schema_migration_statements WHERE version='$version' AND state='applied'")->fetchColumn()===5,'all five statements journaled');
ck((int)$pdo->query("SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='accommodation_transfers' AND INDEX_NAME='uq_m511_accommodation_session'")->fetchColumn()===0,'historical unique replaced only after new guard');
ck($core->migrations()->migrate()===[]&&digest($pdo,$baseline['cols'])===$baseline['digest'],'safe no-op reexecution');
