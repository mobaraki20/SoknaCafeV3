<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES'||getenv('RUNNER_ENVIRONMENT')!=='github-hosted'||getenv('QA_DB_PASSWORD')!=='synthetic-cp116-ci-only')exit(2);
$r=realpath(getenv('RUNNER_TEMP'));$root=realpath($r.'/empty-public');
if($root!==$r.'/empty-public'||!is_file($root.'/install.lock'))exit(3);
$cfg=require $root.'/config.php';if(($cfg['db']['host']??null)!=='127.0.0.1'||($cfg['db']['name']??null)!=='sokna_clean_disposable_qa'||($cfg['app']['storage_dir']??null)!==$r.'/private-public')exit(4);
require $root.'/bootstrap.php';$core=sokna_public_bootstrap($cfg);$p=$core->database();
function need(bool $v,string $n):void{if(!$v)throw new RuntimeException($n);}
$old=trim(file_get_contents($r.'/next-c21/HK/VERSION.txt'));$short='3.0.0-g6.2-workspace.231hn3-scm-ops-c44-pdo-qa-20261215';
need($old==='3.0.0-g6.2-workspace.231hn3-scm-ops-c39-pdo-compatibility-qa-20261214','old_exact_version');
$ids=$p->query('SELECT installation_id FROM installations')->fetchAll(PDO::FETCH_COLUMN);need(count($ids)===1,'one_paired_fixture');$id=$ids[0];
$max=(int)$p->query("SELECT CHARACTER_MAXIMUM_LENGTH FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='installation_heartbeats' AND COLUMN_NAME='local_version'")->fetchColumn();
need($max===64&&strlen($old)>$max&&strlen($short)<=$max,'real_version_column_bound');
$before=$p->query('SELECT * FROM installation_heartbeats')->fetchAll(PDO::FETCH_ASSOC);
$state='';$driver=0;
$p->beginTransaction();try{$core->connectivity()->heartbeat($id,$old,'unavailable',[]);}catch(PDOException $e){$state=(string)($e->errorInfo[0]??$e->getCode());$driver=(int)($e->errorInfo[1]??0);}finally{$p->rollBack();}
need($state==='22001'&&$driver===1406,'actual_original_heartbeat_truncation_error');
need($p->query('SELECT * FROM installation_heartbeats')->fetchAll(PDO::FETCH_ASSOC)===$before,'old_failure_no_mutation');
$p->beginTransaction();try{$core->connectivity()->heartbeat($id,$short,'unavailable',[]);$q=$p->prepare('SELECT local_version FROM installation_heartbeats WHERE installation_id=?');$q->execute([$id]);need($q->fetchColumn()===$short,'short_identity_roundtrip_exact');}finally{$p->rollBack();}
need($p->query('SELECT * FROM installation_heartbeats')->fetchAll(PDO::FETCH_ASSOC)===$before,'diagnostic_rollback_preserves_fixture');
echo json_encode(['status'=>'CONFIRMED_EXACT_HN3_HEARTBEAT_VERSION_COLUMN_OVERFLOW','old_version_length'=>strlen($old),'column_length'=>$max,'sqlstate'=>$state,'driver_code'=>$driver,'short_version_length'=>strlen($short),'short_version_roundtrip'=>true,'diagnostic_rollback'=>true],JSON_THROW_ON_ERROR);
