<?php
declare(strict_types=1);
// Disposable QA only. The runner's private database and loopback HTTP address
// are fixed; never accepts a production address or real installation data.
$base='/tmp/sokna-item-review/source';
$fixture='/tmp/item-qa';
$secretFile=$fixture.'/loopback-fixture-key';
require_once $base.'/public/bootstrap.php';
spl_autoload_register(function(string $class) use($base):void {
    $prefix='Sokna\\Local\\';
    if (str_starts_with($class,$prefix)) require_once $base.'/local/src/'.str_replace('\\','/',substr($class,strlen($prefix))).'.php';
});
function qaCheck(bool $ok,string $label):void {
    if (!$ok) throw new RuntimeException($label);
    echo "PASS ".$label."\n";
}
function qaDb(string $schema=''):PDO {
    if (!in_array($schema,['','item_discount_qa','item_sync_public_qa'],true)) throw new RuntimeException('fixture schema only');
    return new PDO('mysql:unix_socket=/tmp/item-db/db.sock;charset=utf8mb4'.($schema===''?'':';dbname='.$schema),'root','',[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION,PDO::ATTR_DEFAULT_FETCH_MODE=>PDO::FETCH_ASSOC]);
}
$mode=PHP_SAPI==='cli-server'?'serve':($argv[1]??'');
if ($mode==='setup') {
    $server=qaDb();
    $server->exec("CREATE DATABASE item_sync_public_qa CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci");
    $db=qaDb('item_sync_public_qa');
    $migrations=new Sokna\PublicEdge\Core\Migrations($db,$base.'/public/database/migrations');
    qaCheck(count($migrations->migrate())===13,'Public clean native migration ledger');
    qaCheck($migrations->migrate()===[],'Public migration re-run is idempotent');
    $db->exec("INSERT INTO installations(installation_id,display_name) VALUES('qa','Synthetic QA')");
    file_put_contents($secretFile,bin2hex(random_bytes(32)),LOCK_EX);
    chmod($secretFile,0600);
    exit;
}
if ($mode==='serve') {
    $path='/api/v1/local/guest/publish';
    if (($_SERVER['REQUEST_METHOD']??'')!=='POST'||($_SERVER['REQUEST_URI']??'')!==$path) {
        http_response_code(404);
        exit;
    }
    $core=sokna_public_bootstrap([
        'db'=>['host'=>'localhost','port'=>'3306','name'=>'item_sync_public_qa','user'=>'root'],
        'app'=>['storage_dir'=>$fixture.'/public-loopback-media'],
        'relay'=>['installation_secrets'=>['qa'=>trim((string)file_get_contents($secretFile))]]
    ]);
    $adapter=new Sokna\PublicEdge\Http\GuestSyncHttpAdapter($core);
    $r=$adapter->publish((string)($_SERVER['HTTP_X_SOKNA_INSTALLATION']??''),'POST',$path,
        (string)($_SERVER['HTTP_X_SOKNA_TIMESTAMP']??''),(string)($_SERVER['HTTP_X_SOKNA_NONCE']??''),
        (string)($_SERVER['HTTP_X_SOKNA_SIGNATURE']??''),(string)file_get_contents('php://input'));
    http_response_code((int)$r['status']);
    header('Content-Type: application/json');
    echo json_encode($r['body'],JSON_UNESCAPED_UNICODE|JSON_THROW_ON_ERROR);
    exit;
}
if ($mode!=='test') throw new RuntimeException('fixture mode required');
$db=qaDb('item_sync_public_qa');
$local=qaDb('item_discount_qa');
$client=new Sokna\Local\Domain\PublicEdge\PublicEdgeSyncClient(Sokna\Local\Core\Config::fromArray([
    'installation'=>['id'=>'qa'],
    'public'=>['base_url'=>'http://127.0.0.1:18765','shared_secret'=>trim((string)file_get_contents($secretFile))]
]));
$discount=json_decode((string)file_get_contents($fixture.'/projected-discount.json'),true,512,JSON_THROW_ON_ERROR);
$restored=(new Sokna\Local\Domain\PublicEdge\PublicProjectionBuilder($local))->guestPublish();
$active=function()use($db):array{
    $q=$db->query("SELECT p.revision_id,r.snapshot_json FROM guest_active_revisions p JOIN guest_publish_revisions r ON r.installation_id=p.installation_id AND r.revision_id=p.revision_id WHERE p.installation_id='qa'");
    $row=$q->fetch();
    if(!$row) throw new RuntimeException('active revision absent');
    return [$row['revision_id'],json_decode($row['snapshot_json'],true,512,JSON_THROW_ON_ERROR)];
};
$item=function(array $snapshot):array {
    foreach ($snapshot['catalogs'] as $catalog) foreach ($catalog['items'] as $i) if ($i['name']==='QA discount renamed') return $i;
    throw new RuntimeException('expected fixture item absent');
};
$send=fn(array $p)=>$client->postRaw('/api/v1/local/guest/publish',$p+['authority_epoch'=>1]);
$r=$send($discount);
qaCheck($r['status']===200&&($r['body']['active']??false)===true,'native signed HTTP publish accepted');
[$rev,$snap]=$active();
qaCheck($rev===$discount['revision_id']&&$snap===$discount['snapshot'],'discount revision exact durable readback');
$i=$item($snap);
qaCheck($i['price']===170000&&$i['discount_reference_price']===200000,'effective and original prices persisted in Public');
$r=$send($discount);
qaCheck($r['status']===200&&($r['body']['deduplicated']??false)===true,'fresh signed retry idempotent');
$r=$send($restored);
qaCheck($r['status']===200&&($r['body']['active']??false)===true,'ending discount published');
[$rev,$snap]=$active();
qaCheck($rev===$restored['revision_id']&&$snap===$restored['snapshot'],'restored revision exact durable readback');
$i=$item($snap);
qaCheck($i['price']===200000&&$i['discount_reference_price']===null,'Public no longer advertises ended discount');
echo json_encode(['status'=>'PASS','scope'=>'actual Local sync client and Public GuestSyncHttpAdapter over loopback HTTP, native disposable MariaDB; not full Public bootstrap routing or operational host','production_authorized'=>false],JSON_THROW_ON_ERROR)."\n";
