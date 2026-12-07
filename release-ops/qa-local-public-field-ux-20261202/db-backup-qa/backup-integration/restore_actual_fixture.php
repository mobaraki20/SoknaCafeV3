<?php
declare(strict_types=1);
// Only restore to a fresh, disposable MariaDB CI database. Never use live data.
if(getenv('GITHUB_ACTIONS')!=='true'||getenv('SOKNA_DB_BACKUP_QA')!=='YES')throw new RuntimeException('isolated CI only');
[$script,$root,$storage,$tx]=$argv;
if(!str_starts_with($root,getenv('RUNNER_TEMP').'/')||!str_starts_with($storage,getenv('RUNNER_TEMP').'/')||!preg_match('/\A[0-9]{8}-[0-9]{6}-[a-f0-9]{10}\z/',$tx))throw new RuntimeException('fixture scope');
require $root.'/src/Backup/PublicBackupEnvelope.php';
require $root.'/src/Backup/ActivationBackupReceipt.php';
use Sokna\PublicEdge\Backup\PublicBackupEnvelope as Envelope;
use Sokna\PublicEdge\Backup\ActivationBackupReceipt as Receipt;
function ck(bool $b,string $label):void {if(!$b)throw new RuntimeException($label);echo 'PASS '.$label.PHP_EOL;}
function denied(callable $fn,string $label,?string $code=null):void{
    try{$fn();}catch(Throwable $e){ck($code===null||$e->getMessage()===$code,$label);return;}
    throw new RuntimeException('unexpected acceptance '.$label);
}
function connect(string $name=''):PDO{
    if(!in_array($name,['','sokna_clean_35ju_qa','sokna_integrated_restored_qa'],true))throw new RuntimeException('fixture schema only');
    $p=new PDO('mysql:host=127.0.0.1;port=3306;charset=utf8mb4'.($name===''?'':';dbname='.$name),'root','fixture-db-only',[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION,PDO::ATTR_STRINGIFY_FETCHES=>true,PDO::ATTR_EMULATE_PREPARES=>false]);
    $p->exec("SET time_zone='+00:00'");return $p;
}
function ident(string $s):string{if(!preg_match('/^[a-zA-Z0-9_]+$/D',$s))throw new RuntimeException('fixture identifier');return chr(96).$s.chr(96);}
function fingerprint(PDO $p,array $tables):array{
    $out=[];
    foreach($tables as $t){
        $q=ident($t);$ddl=$p->query('SHOW CREATE TABLE '.$q)->fetch(PDO::FETCH_NUM)[1];
        $rows=[];foreach($p->query('SELECT * FROM '.$q)->fetchAll(PDO::FETCH_NUM) as $r)
            $rows[]=json_encode(array_map(fn($v)=>$v===null?null:base64_encode((string)$v),$r),JSON_THROW_ON_ERROR);
        sort($rows,SORT_STRING);$out[$t]=[$ddl,count($rows),hash('sha256',implode("\n",$rows))];
    }
    return $out;
}

$cfg=require $root.'/config.php';
ck(($cfg['db']['host']??null)==='127.0.0.1'&&($cfg['db']['name']??null)==='sokna_clean_35ju_qa','disposable native source only');
$rawKey=base64_decode($cfg['relay']['secret_encryption_key_base64'],true);
ck(is_string($rawKey)&&strlen($rawKey)===32,'persistent encryption root available');
$key=hash_hkdf('sha256',$rawKey,32,'sokna-public-db-update-backup-v1');sodium_memzero($rawKey);
$dir=$storage.'/maintenance-v4/public-db-recovery-v1';$path=$dir.'/'.$tx.'.sokna-db';
$wire=file_get_contents($dir.'/'.$tx.'.receipt');$record=json_decode(base64_decode(explode('.',$wire,2)[1],true),true,64,JSON_THROW_ON_ERROR);
Receipt::verify($dir,$record['context'],$wire,$key);
ck($record['context']['transaction_id']===$tx,'actual transaction receipt verified');
$p=connect('sokna_clean_35ju_qa');$admin=connect();
if(count($argv)===6){
    [$ignored,$ignoredRoot,$ignoredStorage,$ignoredTx,$profilePath,$profileSha]=$argv;
    ck(str_starts_with($profilePath,getenv('RUNNER_TEMP').'/')&&is_file($profilePath)&&!is_link($profilePath)
       &&hash_file('sha256',$profilePath)===$profileSha,'exact origin backup profile');
    $tables=json_decode(file_get_contents($profilePath),true,64,JSON_THROW_ON_ERROR)['tables'];
}else{
    // Historical same-schema fixture: retain the existing target profile fallback.
    ck(count($argv)===4,'fixture arguments');
    $tables=json_decode(file_get_contents($root.'/resources/public-db-backup-profile-v1.json'),true,64,JSON_THROW_ON_ERROR)['tables'];
}
ck(is_array($tables)&&$tables!==[]&&count($tables)===count(array_unique($tables)),'nonempty unique expected origin tables');
$actual=$p->query("SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_TYPE='BASE TABLE' ORDER BY TABLE_NAME")->fetchAll(PDO::FETCH_COLUMN);
sort($tables,SORT_STRING);sort($actual,SORT_STRING);ck($actual===$tables,'all exact origin tables in actual backup');
$before=fingerprint($p,$tables);
$admin->exec('CREATE DATABASE sokna_integrated_restored_qa CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci');
$q=connect('sokna_integrated_restored_qa');$q->exec('SET FOREIGN_KEY_CHECKS=0');$active=null;$stmt=null;
try{
 foreach(Envelope::open($path,$tx,$key) as $r){
  if($r['kind']==='schema'){$q->exec('SET SESSION sql_mode='.$q->quote($r['sql_mode']));continue;}
  if($r['kind']==='table'){$active=$r['name'];$q->exec($r['ddl']);$cols=$r['columns'];$stmt=$q->prepare('INSERT INTO '.ident($active).' ('.implode(',',array_map('ident',$cols)).') VALUES ('.implode(',',array_fill(0,count($cols),'?')).')');}
  elseif($r['kind']==='row'){if($active!==$r['table']||$stmt===null)throw new RuntimeException('fixture restore order');$stmt->execute(array_map(fn($v)=>$v===null?null:base64_decode($v,true),$r['values']));}
 }
}finally{$q->exec('SET FOREIGN_KEY_CHECKS=1');sodium_memzero($key);}
ck(fingerprint($q,$tables)===$before,'actual update archive independently restores all origin schema definitions and every row');
$restored=$q->query("SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_TYPE='BASE TABLE' ORDER BY TABLE_NAME")->fetchAll(PDO::FETCH_COLUMN);
sort($restored,SORT_STRING);ck($restored===$tables,'no missing or unexpected restored tables');
ck(fingerprint($p,$tables)===$before,'source unchanged during independent restore');
