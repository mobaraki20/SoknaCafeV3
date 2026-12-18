<?php
declare(strict_types=1);
if(getenv('GITHUB_ACTIONS')!=='true'||getenv('SOKNA_QA_DISPOSABLE')!=='YES')exit(2);
$root=$argv[1];$dir=$argv[2];$i=(int)$argv[3];$facts=json_decode(file_get_contents($dir.'/facts.json'),true,512,JSON_THROW_ON_ERROR);
require $root.'/Web/bootstrap.php';$core=sokna_local_bootstrap(require $root.'/config.php');$pdo=$core->database();
$actor=$pdo->query("SELECT id,role FROM users WHERE username='c69-owner'")->fetch(PDO::FETCH_ASSOC);
$connection=(int)$pdo->query('SELECT CONNECTION_ID()')->fetchColumn();
file_put_contents($dir.'/ready-'.$i,(string)$connection);
$deadline=microtime(true)+30;while(!is_file($dir.'/release')){if(microtime(true)>$deadline)throw new RuntimeException('BARRIER_TIMEOUT');usleep(10000);clearstatcache();}
$start=microtime(true);
try{$result=$core->staffConsumptionPosting()->postForPersonnel((int)$facts['race'],$facts['inputs'][$i],$actor);$out=['status'=>'posted','payable'=>$result['payable_amount'],'consumption_id'=>$result['consumption_id']];}
catch(\Sokna\Local\Domain\StaffConsumption\StaffConsumptionException $e){$out=['status'=>$e->errorCode];}
$out['connection']=$connection;$out['start']=$start;$out['finish']=microtime(true);
echo json_encode($out,JSON_THROW_ON_ERROR);
