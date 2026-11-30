<?php
declare(strict_types=1);
// QA candidate, standalone Local OS operator tool; not a web endpoint.
// A report is not an unlock token. Never mutates receipts, orders or browser storage.
if(PHP_SAPI!=='cli'){http_response_code(404);exit;}
if($argc!==5){fwrite(STDERR,"Usage: php local-order-receipt-readonly.php /path/to/Local-Web request_id user:N original_table_id\n");exit(2);}
function gate(bool $ok,string $code):void{if(!$ok)throw new RuntimeException($code);}
function one(PDO $p,string $sql,array $args):?array{$q=$p->prepare($sql);$q->execute($args);$r=$q->fetch(PDO::FETCH_ASSOC);return is_array($r)?$r:null;}
function obj(?string $s):array{$v=json_decode($s??'{}',true,64,JSON_THROW_ON_ERROR);return is_array($v)?$v:[];}
function safeCode(mixed $v):string{$s=(string)$v;return preg_match('/^[a-zA-Z0-9_.:-]{1,80}$/D',$s)?$s:'';}
try{
 [$script,$input,$request,$actor,$table]=$argv;
 gate(preg_match('/^[A-Za-z0-9._:-]{1,96}$/D',$request)===1&&preg_match('/^user:([1-9][0-9]{0,9})$/D',$actor,$am)===1&&preg_match('/^[1-9][0-9]{0,9}$/D',$table)===1,'INVALID_IDENTITY');
 $root=realpath($input);gate(is_string($root)&&is_dir($root),'INVALID_WEB_ROOT');
 $scriptPath=realpath($script);gate(is_string($scriptPath)&&!str_starts_with(strtolower(str_replace('\\','/',$scriptPath)),strtolower(str_replace('\\','/',$root)).'/'),'TOOL_MUST_BE_OUTSIDE_WEBROOT');
 $cfgPath=dirname($root).DIRECTORY_SEPARATOR.'config.php';
 // Windows Slot/Junction can resolve into a slot directory; the config owner
 // is the parent of the supplied logical Web path, not the slot parent.
 $logical=rtrim($input,'/\\');$logicalCfg=dirname($logical).DIRECTORY_SEPARATOR.'config.php';
 if(is_file($logicalCfg))$cfgPath=$logicalCfg;
 gate(is_file($cfgPath),'LOCAL_CONFIG_NOT_FOUND');
 $cfg=require $cfgPath;
 gate(is_array($cfg)&&is_string($cfg['installation']['id']??null)&&$cfg['installation']['id']!=='','LOCAL_CONFIG_INVALID');
 require_once $root.'/src/Core/Config.php';require_once $root.'/src/Core/Database.php';
 $p=\Sokna\Local\Core\Database::connect(\Sokna\Local\Core\Config::fromArray($cfg));
 $iid=$cfg['installation']['id'];$trace='skt1-'.substr(hash('sha256',$iid."\0".$request),0,32);
 $p->exec('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ');
 $p->exec('START TRANSACTION WITH CONSISTENT SNAPSHOT, READ ONLY');
 try{
  $out=['format'=>'sokna-local-order-receipt-review-v1','captured_at'=>gmdate('c'),'trace_id'=>$trace,'original_table_id'=>(int)$table,'status'=>'UNKNOWN_KEEP_FENCED','proof'=>'none','receipt_state'=>null,'ack_state'=>null,'ack_delivery_state'=>null,'request_actor_verified'=>false,'original_table_verified'=>false,'read_only'=>true,'unlock_authorized'=>false,'resubmit_authorized'=>false,'production_authorized'=>false];
  $r=one($p,'SELECT kind,actor_projection_id,state,result_json,error_code FROM lan_staff_realtime_receipts WHERE installation_id=? AND request_id=?',[$iid,$request]);
  if($r!==null&&($r['kind']!=='table_draft.finalize_atomic'||!hash_equals($actor,(string)$r['actor_projection_id']))){
   // No result, existence, or other actor's order details are disclosed.
   $out['status']='IDENTITY_MISMATCH_KEEP_FENCED';
  }else{
   $ack=one($p,'SELECT state,result_json,error_code,delivery_state FROM public_realtime_ack_outbox WHERE request_id=?',[$request]);
   if($ack!==null){$out['ack_state']=safeCode($ack['state']);$out['ack_delivery_state']=safeCode($ack['delivery_state']);}
   if($r!==null){
    $out['request_actor_verified']=true;$out['receipt_state']=safeCode($r['state']);
    $value=obj($r['result_json']);$t=$value['_transport_trace']??[];
    $traceMatches=is_array($t)&&($t['trace_id']??null)===$trace&&($t['local_state']??null)===$r['state'];
    $conflict=$ack!==null&&($ack['state']!==$r['state']||obj($ack['result_json'])!=$value||(string)$ack['error_code']!==(string)$r['error_code']);
    if($conflict)$out['status']='ACK_RECEIPT_CONFLICT_KEEP_FENCED';
    elseif($r['state']==='committed'&&$traceMatches&&($value['success']??null)===true&&($value['atomic']??null)===true&&(int)($value['order_id']??0)>0&&(int)($value['draft_id']??0)>0){
     $order=one($p,'SELECT id,client_token,table_id,session_id,created_by_user_id,business_order_number,status FROM orders WHERE id=?',[(int)$value['order_id']]);
     $draft=one($p,'SELECT id,table_id,state,version,finalized_by_user_id,final_order_id FROM table_drafts WHERE id=?',[(int)$value['draft_id']]);
     // StaffQuickOrderService::requestToken prefixes the deterministic draft token.
     $expectedToken='staff-draft-'.(int)$value['draft_id'].'-'.substr(hash('sha256','sokna-table-draft:'.(int)$value['draft_id']),0,32);
     if($order!==null&&$draft!==null&&$draft['state']==='finalized'&&(int)$draft['final_order_id']===(int)$order['id']&&(int)$draft['table_id']===(int)$table&&(int)$draft['finalized_by_user_id']===(int)$am[1]&&(int)$order['created_by_user_id']===(int)$am[1]&&(int)$draft['version']===(int)($value['draft_version']??0)&&hash_equals($expectedToken,(string)$order['client_token'])&&(int)$order['business_order_number']===(int)($value['order_number']??0)){
      $out['status']='CANONICAL_COMMIT_VERIFIED';$out['proof']='exact_atomic_receipt_and_draft_order_link';$out['original_table_verified']=true;
      $out['order']=['id'=>(int)$order['id'],'number'=>(int)$order['business_order_number'],'current_table_id'=>(int)$order['table_id'],'status'=>safeCode($order['status'])];
     }else $out['status']='COMMITTED_RECEIPT_LINK_UNVERIFIED_KEEP_FENCED';
    }elseif($r['state']==='rejected'&&$traceMatches&&($value['success']??null)===false&&safeCode($r['error_code'])!==''&&$r['error_code']!=='request_id_conflict'){
     $out['status']='CANONICAL_REJECTION_FOUND_TABLE_NOT_PROVEN';$out['proof']='exact_actor_and_request_receipt_only';$out['error_code']=safeCode($r['error_code']);
    }elseif(in_array($r['state'],['processing','unknown_review'],true))$out['status']='LEGACY_OR_UNKNOWN_KEEP_FENCED';
    else $out['status']='UNVERIFIED_RECEIPT_KEEP_FENCED';
   }elseif($ack!==null)$out['status']='ACK_ONLY_KEEP_FENCED';
   // An absent receipt is never evidence of nonexecution. The original intent
   // may predate atomic dispatch or originate in a restored installation.
  }
 }finally{$p->exec('ROLLBACK');}
 echo json_encode($out,JSON_PRETTY_PRINT|JSON_UNESCAPED_SLASHES|JSON_THROW_ON_ERROR),PHP_EOL;
}catch(Throwable $e){fwrite(STDERR,"REVIEW_FAILED_KEEP_FENCED\n");exit(3);}
