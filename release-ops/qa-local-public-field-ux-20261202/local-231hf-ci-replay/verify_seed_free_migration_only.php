<?php
declare(strict_types=1);
// Focused DB test using exact shipped SQL and actual shipped migration runner.
// Not a clean installer or Maintenance panel test; no original account data.
function ck(bool $ok,string $code):void{if(!$ok)throw new RuntimeException($code);}
ck(getenv('GITHUB_ACTIONS')==='true'&&getenv('RUNNER_OS')==='Linux'&&getenv('SOKNA_SEED_FREE_LEDGER_CI')==='YES','DISPOSABLE_ONLY');
$root=realpath($argv[1]??'');
$tmp=realpath((string)getenv('RUNNER_TEMP'));
ck(is_string($root)&&is_string($tmp)&&str_starts_with($root,$tmp.'/'),'DISPOSABLE_ROOT_ONLY');
require $root.'/src/Core/MigrationExecutionException.php';
require $root.'/src/Core/Migrations.php';
use Sokna\Local\Core\Migrations;
$db=new PDO('mysql:host=127.0.0.1;port=3306;dbname=sokna_seedfree_fixture;charset=utf8mb4','root','fixture-db-only',[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
ck($db->query('SELECT DATABASE()')->fetchColumn()==='sokna_seedfree_fixture','FIXTURE_DB_ONLY');
$dir=$root.'/database/migrations';
$tables=['users','user_capabilities','personnel','remote_user_credentials','user_preparation_areas'];
$ddl=[];
foreach(['0001_m2_platform_core.sql','0005_m5_preparation.sql','0017_g1_admin_controls.sql','0026_q3_remote_credentials.sql'] as $file){
  foreach(Migrations::splitStatements(file_get_contents($dir.'/'.$file)) as $stmt){
    if(preg_match('/^CREATE TABLE IF NOT EXISTS ([a-z_]+)\s*\(/i',$stmt,$m)&&in_array($m[1],$tables,true))$ddl[$m[1]]=$stmt;
  }
}
foreach($tables as $t){ck(isset($ddl[$t]),'ACCOUNT_SCHEMA_MISSING');$db->exec($ddl[$t]);}
foreach(Migrations::splitStatements(file_get_contents($dir.'/0029_unified_staff_auth.sql')) as $stmt){
  if(preg_match('/^(ALTER TABLE remote_user_credentials|CREATE INDEX IF NOT EXISTS idx_remote_user_credentials_source_mode)/i',$stmt))$db->exec($stmt);
}
$subset=$tmp.'/seed-free-migration-subset';
ck(mkdir($subset),'SUBSET_DIR');
$ids=['0079_cafe_staff_initial_accounts','0081_mohammad_buyer_inventory_expenses'];
foreach($ids as $id){$sql=file_get_contents($dir.'/'.$id.'.sql');ck(Migrations::splitStatements($sql)===['SELECT 1'],'NOT_EXACT_NOOP');ck(file_put_contents($subset.'/'.$id.'.sql',$sql)===strlen($sql),'SUBSET_WRITE');}
$m=new Migrations($db,$subset);
ck($m->migrate()===$ids,'EMPTY_APPLY');
foreach($tables as $t)ck((int)$db->query("SELECT COUNT(*) FROM $t")->fetchColumn()===0,'EMPTY_ACCOUNT_ROWS');
$db->prepare("INSERT INTO users(username,password_hash,display_name,role,active) VALUES(?,?,?,'admin',1)")->execute(['qa-admin',password_hash('synthetic-admin-fixture',PASSWORD_DEFAULT),'QA Admin']);
$db->prepare("INSERT INTO users(username,password_hash,display_name,role,active) VALUES(?,?,?,'operator',1)")->execute(['qa-operator',password_hash('synthetic-operator-fixture',PASSWORD_DEFAULT),'QA Operator']);
$id=(int)$db->lastInsertId();
$db->prepare("INSERT INTO remote_user_credentials(user_id,password_hash,credential_version,source_mode) VALUES(?,?,7,'local_password')")->execute([$id,password_hash('synthetic-remote-fixture',PASSWORD_DEFAULT)]);
$db->prepare("INSERT INTO personnel(display_name,linked_user_id,job_title,active) VALUES(?,?,?,1)")->execute(['QA Operator',$id,'QA']);
$db->prepare("INSERT INTO user_capabilities(user_id,capability,enabled) VALUES(?,'orders_floor',1)")->execute([$id]);
$db->prepare("INSERT INTO user_preparation_areas(user_id,area_key) VALUES(?,'kitchen')")->execute([$id]);
function digest(PDO $db):string {
  $all=[];
  foreach(['users'=>'id','personnel'=>'id','remote_user_credentials'=>'user_id','user_capabilities'=>'user_id,capability','user_preparation_areas'=>'user_id,area_key'] as $t=>$o)
    $all[$t]=$db->query("SELECT * FROM $t ORDER BY $o")->fetchAll(PDO::FETCH_ASSOC);
  return hash('sha256',json_encode($all,JSON_THROW_ON_ERROR));
}
$before=digest($db);$versions="'".implode("','",$ids)."'";
$db->exec("UPDATE schema_migration_statements SET statement_sha256=REPEAT('a',64) WHERE version IN ($versions)");
$legacy=$db->query("SELECT * FROM schema_migration_statements ORDER BY version,ordinal_no")->fetchAll(PDO::FETCH_ASSOC);
ck($m->migrate()===[]&&digest($db)===$before,'APPLIED_ACCOUNTS_CHANGED');
ck($db->query("SELECT * FROM schema_migration_statements ORDER BY version,ordinal_no")->fetchAll(PDO::FETCH_ASSOC)===$legacy,'LEGACY_JOURNAL_CHANGED');
$db->exec("DELETE FROM schema_migration_statements WHERE version IN ($versions)");
$db->exec("DELETE FROM schema_migrations WHERE version IN ($versions)");
ck($m->migrate()===$ids&&digest($db)===$before,'PENDING_ACCOUNTS_CHANGED');
ck($m->migrate()===[]&&digest($db)===$before,'REPLAY_NOT_IDEMPOTENT');
$db->exec("DELETE FROM schema_migrations WHERE version='".$ids[0]."'");
$db->exec("UPDATE schema_migration_statements SET state='running',statement_sha256=REPEAT('b',64) WHERE version='".$ids[0]."'");
$blocked=false;try{$m->migrate();}catch(RuntimeException $e){$blocked=str_contains($e->getMessage(),'Unverified old data-migration journal requires recovery');}
ck($blocked&&digest($db)===$before,'INCOMPLETE_JOURNAL_NOT_BLOCKED');
$db->exec("DELETE FROM schema_migration_statements WHERE version='".$ids[0]."'");
ck($m->migrate()===[$ids[0]]&&digest($db)===$before,'FIXTURE_RECOVERY_FAILED');
$receipt=['status'=>'PASS','scope'=>'EXACT_TWO_RETIRED_ACCOUNT_MIGRATIONS_AND_SHIPPED_RUNNER_DISPOSABLE_MARIADB','package_sha256'=>'246ee20bc2e6e9ef9263056b10c87a89be70a34005432736323e9a37d7588b59','empty_account_tables'=>true,'existing_account_rows_unchanged'=>true,'completed_legacy_journal_unchanged'=>true,'pending_retired_seeds_noop'=>true,'incomplete_journal_fail_closed'=>true,'synthetic_fixture_recovery'=>true,'full_windows_clean'=>'NOT_PROVEN','actual_HB_GF_panel'=>'NOT_RUN','production_authorized'=>false];
file_put_contents($tmp.'/seed-free-ledger-receipt.json',json_encode($receipt,JSON_PRETTY_PRINT|JSON_THROW_ON_ERROR)."\n");
echo "PASS focused retired account migration and ledger tests\n";
