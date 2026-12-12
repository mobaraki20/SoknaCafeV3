<?php
declare(strict_types=1);
if(PHP_SAPI!=='cli'||getenv('SOKNA_QA_DISPOSABLE')!=='YES')exit(2);
$root=realpath($argv[1]);if(!$root||basename($root)!=='house-lab'||!str_starts_with($root,realpath(getenv('RUNNER_TEMP')).'/'))exit(2);
$p=new PDO('mysql:host=127.0.0.1;port=3306;charset=utf8mb4','root',getenv('QA_DB_PASSWORD'),[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
$p->exec('CREATE DATABASE sokna_house_c07 CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci');$p->exec('USE sokna_house_c07');
$schema=file_get_contents($root.'/database/schema.sql');
foreach(array_filter(array_map('trim',preg_split('/;\s*(?:\r?\n|$)/',str_replace('{{prefix}}','c07h_',$schema)))) as $sql)$p->exec($sql);
$d=require $root.'/data/defaults.php';$d['settings']['site_url']='http://127.0.0.1:18888';$d['settings']['cafe_api_token_hash']=hash('sha256','synthetic-c07-house-only');
$b=chr(96);$q=$p->prepare('INSERT INTO c07h_settings ('.$b.'key'.$b.','.$b.'value'.$b.') VALUES (?,?)');foreach($d['settings'] as $k=>$v)$q->execute([$k,is_string($v)?$v:json_encode($v)]);
$d['features']['cafe']=1;$q=$p->prepare('INSERT INTO c07h_features (feature_key,enabled) VALUES (?,?)');foreach($d['features'] as $k=>$v)$q->execute([$k,$v]);
$p->exec("INSERT INTO c07h_rooms (name,slug,standard_capacity,max_capacity,base_rate,extra_person_rate,active,sort_order) VALUES ('Room A','qa-a',2,2,100000,0,1,1),('Room B','qa-b',2,2,100000,0,1,2)");
$p->exec("INSERT INTO c07h_guests(display_name,phone_normalized) VALUES('QA Guest','09120000000')");
$q=$p->prepare("INSERT INTO c07h_reservations(code,guest_id,guest_name_snapshot,status) VALUES (?,1,'QA Guest','confirmed')");
foreach(['QA-R1'=>[1],'QA-R2'=>[2],'QA-MULTI'=>[1,2]] as $code=>$rooms){$q->execute([$code]);$id=(int)$p->lastInsertId();$t=$p->prepare('INSERT INTO c07h_reservation_rooms(reservation_id,room_id,room_name_snapshot,check_in,check_out) VALUES(?,?,?,?,?)');$now=new DateTimeImmutable('now',new DateTimeZone('Asia/Tehran'));foreach($rooms as $rid)$t->execute([$id,$rid,$rid===1?'Room A':'Room B',$now->modify('-1 day')->format('Y-m-d'),$now->modify('+1 day')->format('Y-m-d')]);}
$p->prepare("INSERT INTO c07h_schema_migrations(version,checksum,operation_id,status) VALUES('2.6.0-rc7-qa1',?,'clean-install','success')")->execute([hash('sha256',$schema)]);
foreach(['config','storage','storage/logs','storage/backups','uploads'] as $d)if(!is_dir($root.'/'.$d))mkdir($root.'/'.$d,0750,true);
$cfg=['db'=>['host'=>'127.0.0.1','port'=>3306,'name'=>'sokna_house_c07','user'=>'root','pass'=>getenv('QA_DB_PASSWORD'),'prefix'=>'c07h_'],'timezone'=>'Asia/Tehran','session_name'=>'c07_house_lab','app_key'=>bin2hex(random_bytes(32)),'cafe_api'=>['token_hash'=>'','allow_http_localhost'=>true,'trust_proxy_https'=>false,'trusted_proxy_ips'=>[]]];
file_put_contents($root.'/config/config.php','<?php return '.var_export($cfg,true).';');
echo "PASS disposable exact House schema, synthetic reservations and token\n";
