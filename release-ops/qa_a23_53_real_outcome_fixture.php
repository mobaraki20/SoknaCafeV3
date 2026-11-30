<?php
declare(strict_types=1);
// Only synthetic QA installations; do not copy field configuration or business data.
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES'||getenv('QA_DB_PASSWORD')!=='synthetic-cp116-ci-only'||getenv('GITHUB_ACTIONS')!=='true')exit(2);
$w=realpath($argv[1]);if(!$w||!str_starts_with($w,getenv('RUNNER_TEMP').'/'))exit(2);
$mode=$argv[2];$f=json_decode(file_get_contents($w.'/cp144-fixture.json'),true,512,JSON_THROW_ON_ERROR);
function ck($v,$m){if(!$v)throw new RuntimeException($m);echo "PASS $m\n";}
if(in_array($mode,['public-init','expire','public-claim-expired'],true)){
 require $w.'/public/bootstrap.php';$cfg=require $w.'/public/config.php';
 if(($cfg['db']['host']??'')!=='127.0.0.1'||($cfg['db']['name']??'')!=='sokna_cp150_public')exit(2);
 $core=sokna_public_bootstrap($cfg);$p=$core->database();
 if($mode==='public-init'){
  $x=json_decode(file_get_contents($w.'/outcome-private.json'),true,512,JSON_THROW_ON_ERROR);
  $p->prepare('UPDATE auth_projections SET lan_base_url=?,lan_token=?,lan_token_expires_at=? WHERE installation_id=? AND projection_id=?')->execute(['https://127.0.0.1:18781',$x['token'],gmdate('Y-m-d H:i:s',strtotime($x['token_exp'])),$f['installation'],$x['actor']]);
  ck($core->migrations()->pendingVersions()===[],'actual Public schema current');exit;
 }
 if($mode==='expire'){
  $q=$p->prepare("UPDATE realtime_requests SET expires_at=DATE_SUB(UTC_TIMESTAMP(),INTERVAL 1 SECOND) WHERE installation_id=? AND request_id=? AND state='queued'");$q->execute([$f['installation'],$argv[3]]);ck($q->rowCount()===1,'simulate elapsed queue deadline only');exit;
 }
 $r=$core->realtime()->claim($f['installation'],20,0);
 ck(($r['status']??0)===404&&($r['body']['error']??'')==='empty_queue','worker never claims expired queue');exit;
}
require $w.'/local/bootstrap.php';$cfg=require $w.'/config.php';
if(($cfg['db']['host']??'')!=='127.0.0.1'||($cfg['db']['name']??'')!=='sokna_cp150')exit(2);
if($mode==='init'){
 $cfg['lan_staff']=['enabled'=>true,'base_url'=>'https://127.0.0.1:18781','allowed_origin'=>'http://127.0.0.1:18766'];
 file_put_contents($w.'/config.php','<?php return '.var_export($cfg,true).';');
}
$core=sokna_local_bootstrap($cfg);$p=$core->database();
if($mode==='init'){
 $p->exec("INSERT INTO menus(menu_key,name,status) VALUES('qa53-real-menu','QA53 real menu','active')");
 $menu=(int)$p->lastInsertId();$p->prepare('INSERT INTO menu_categories(menu_id,category_id) VALUES(?,?)')->execute([$menu,$f['category_id']]);$p->prepare('INSERT INTO menu_items(menu_id,item_id) VALUES(?,?)')->execute([$menu,$f['tax_item']]);
 $actor='user:'.(int)$p->query("SELECT id FROM users WHERE username='qa-target'")->fetchColumn();
 $t=$core->publicEdgeSyncClient()->mintLanStaffToken($actor,43200);ck($t['token']!=='','actual signed LAN token');
 $cases=[];foreach(['lan-only','lan-plus-expired','public-only-expired','public-commit','stale-session','legacy-unknown','worker-expired','not-sent'] as $i=>$name){
  $n=70+$i;$p->prepare('INSERT INTO cafe_tables(name,table_number,code,access_token,sort_order) VALUES(?,?,?,?,?)')->execute(['QA53 '.$name,$n,'qa53-'.$n,'qa53-access-'.$n,$n]);$tid=(int)$p->lastInsertId();
  $rid='qa53-real-'.$name;$payload=['table_id'=>$tid,'expected_version'=>0,'expected_session_id'=>$name==='stale-session'?999999:0,'note'=>'','items'=>[['id'=>(int)$f['tax_item'],'quantity'=>2,'expected_price'=>100000,'note'=>'','fulfillment_mode'=>'dine_in','bundle_choice_item_id'=>0]]];
  $env=['request_id'=>$rid,'kind'=>'table_draft.finalize_atomic','created_at'=>gmdate('c'),'expires_at'=>gmdate('c',time()+180),'payload'=>$payload];
  $cases[$name]=['table'=>$tid,'request'=>$rid,'envelope'=>$env];
  if($name==='legacy-unknown'){
   $envelope=$env+['actor_projection_id'=>$actor];$hash=\Sokna\Local\Domain\LanStaff\LanStaffRealtimeReceiptService::requestHash($envelope);
   $p->prepare("INSERT INTO lan_staff_realtime_receipts(installation_id,request_id,request_hash,kind,actor_projection_id,state) VALUES(?,?,?,?,?,'processing')")->execute([$f['installation'],$rid,$hash,$env['kind'],$actor]);
  }
 }
 file_put_contents($w.'/outcome-private.json',json_encode(['actor'=>$actor,'token'=>$t['token'],'token_exp'=>$t['expires_at'],'cases'=>$cases],JSON_THROW_ON_ERROR));chmod($w.'/outcome-private.json',0600);
 ck(count($cases)===8,'eight independent real table fixtures');exit;
}
if($mode==='relay'){
 $r=$core->publicEdgeRelay()->syncRealtimeExchange(8,4,(int)(microtime(true)*1000)+5500);echo json_encode(['processed'=>$r['processed']??0,'acked'=>$r['acked']??0],JSON_THROW_ON_ERROR);exit;
}
if($mode==='state'){
 $x=json_decode(file_get_contents($w.'/outcome-private.json'),true,512,JSON_THROW_ON_ERROR);$out=[];
 foreach($x['cases'] as $k=>$v){
  $q=$p->prepare('SELECT id,status,total_amount FROM orders WHERE table_id=? ORDER BY id');$q->execute([$v['table']]);$orders=$q->fetchAll(PDO::FETCH_ASSOC);
  $q=$p->prepare('SELECT id,state,final_order_id FROM table_drafts WHERE table_id=? ORDER BY id');$q->execute([$v['table']]);$drafts=$q->fetchAll(PDO::FETCH_ASSOC);
  $receipt=$core->lanStaffRealtimeReceipts()->result($f['installation'],$v['request']);
  $out[$k]=['orders'=>$orders,'drafts'=>$drafts,'receipt_state'=>$receipt['state']??null,'order_id'=>(int)($receipt['result']['order_id']??0),'error'=>$receipt['error_code']??''];
 }
 echo json_encode($out,JSON_THROW_ON_ERROR);exit;
}
exit(2);
