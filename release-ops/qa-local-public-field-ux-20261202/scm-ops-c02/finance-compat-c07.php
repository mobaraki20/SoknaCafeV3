<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES')exit(2);
$root=realpath($argv[1]);$w=dirname($root);if(!is_file($w.'/.disposable-gate'))exit(3);
require $root.'/bootstrap.php';$c=sokna_local_bootstrap(require $w.'/config.php');$db=$c->database();$pub=$c->publicEdgePublisher();$client=$c->publicEdgeSyncClient();$op=$argv[2];
function ck($x,$n){if(!$x)throw new RuntimeException($n);echo "PASS $n\n";}
if($op==='migrate'){ck(count($c->migrations()->appliedVersions())===94,'origin 94');$new=$c->migrations()->migrate();ck($new===['0095_accommodation_itemized_transfers'],'exact migration 95');exit;}
if($op==='auth'){$r=$pub->syncAutomaticProjection(5);ck(($r['channels']['auth']['ok']??false)===true,'real signed auth');exit;}
if($op==='seed'){
 $day=$c->businessClock()->assignment()['business_date'];$from=(new DateTimeImmutable($day))->modify('-365 days')->format('Y-m-d');$r=$c->reporting()->departmentSalesReport($from,$day,[]);
 file_put_contents($w.'/department-reference.json',json_encode(['from'=>$from,'to'=>$day,'all'=>$r['totals']],JSON_THROW_ON_ERROR));exit;
}
if($op==='publish'){
 $pub->seedProjectionInvalidations(['reports'],'projection.manual');
 $r=$pub->syncProjectionModelsV2(250,4,8,(int)(microtime(true)*1000)+20000,['reports']);
 ck(($r['success']??false)===true,'actual signed report V2 delivery');
 $remote=new PDO('mysql:host=127.0.0.1;port=3306;dbname=sokna_c07_exact_public','root',getenv('QA_DB_PASSWORD'),[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
 $row=$remote->query("SELECT payload_json FROM remote_read_models WHERE model_key='reports'")->fetchColumn();ck(is_string($row),'actual stored signed report');
 $m=json_decode($row,true,512,JSON_THROW_ON_ERROR);$a=$m['archive'];$kind=isset($a['items_packed'])?'packed':(isset($a['items'])?'legacy':'unavailable');
 ck($kind===$argv[3],'negotiated actual wire archive '.$kind);
 if($kind==='packed')ck(($a['items_packed']['count']??0)>=36600,'dense rows not dropped');
 if($kind==='unavailable')ck(($a['items_status']??null)==='unavailable','explicit unavailable scope');
 file_put_contents($w.'/actual-report.json',json_encode($m,JSON_THROW_ON_ERROR));
 if(method_exists($client,'supportsPackedReportArchive'))ck($client->supportsPackedReportArchive()===($argv[4]==='yes'),'actual authenticated receiver capability');
 exit;
}
throw new RuntimeException('unexpected test mode');
