<?php
declare(strict_types=1);
// Only the disposable Windows clean test fixture. Never a real host.
function need(bool $ok, string $code): void { if (!$ok) throw new RuntimeException($code); }
set_exception_handler(static function(Throwable $e): void {
    $msg=$e->getMessage();
    $code=preg_match('/^[A-Z][A-Z0-9_]{2,100}$/D',$msg) ? $msg : 'TEST_EXCEPTION_'.strtoupper(str_replace('\\','_',get_class($e)));
    file_put_contents(getenv('RUNNER_TEMP').'/seed-free-safe-failure.txt',$code);
    exit(1);
});
need(getenv('GITHUB_ACTIONS')==='true' && getenv('RUNNER_OS')==='Windows' && getenv('SOKNA_R186_CI_ONLY')==='YES','CI_ONLY');
$root=realpath($argv[1]??'');
$tmp=realpath((string)getenv('RUNNER_TEMP'));
need(is_string($root)&&is_string($tmp)&&str_starts_with(strtolower($root),strtolower($tmp).DIRECTORY_SEPARATOR),'DISPOSABLE_ROOT_ONLY');
require $root.'/bootstrap.php';
$config=dirname($root).'/config.php';
need(is_file($config),'FIXTURE_CONFIG_MISSING');
$core=sokna_local_bootstrap(require $config);
$db=$core->database();
need($db->query('SELECT DATABASE()')->fetchColumn()==='sokna_ci_clean_windows','FIXTURE_DB_ONLY');
$rows=$db->query('SELECT id,username,password_hash,role,active FROM users ORDER BY id')->fetchAll(PDO::FETCH_ASSOC);
need(count($rows)===1 && $rows[0]['username']==='ci-admin' && $rows[0]['role']==='admin' && (int)$rows[0]['active']===1 && password_verify('disposable-windows-qa-20261126',$rows[0]['password_hash']),'CLEAN_ADMIN_ONLY');
$remote=$db->query('SELECT user_id,password_hash FROM remote_user_credentials')->fetchAll(PDO::FETCH_ASSOC);
need(count($remote)===1 && (int)$remote[0]['user_id']===(int)$rows[0]['id'] && password_verify('disposable-windows-qa-20261126',$remote[0]['password_hash']),'CLEAN_REMOTE_ADMIN_ONLY');
need((int)$db->query('SELECT COUNT(*) FROM personnel')->fetchColumn()===0,'CLEAN_NO_PREDEFINED_PERSONNEL');
$db->prepare("INSERT INTO users(username,password_hash,display_name,role,active) VALUES(?,?,?,'operator',1)")->execute(['qa-operator',password_hash('synthetic-fixture-only',PASSWORD_DEFAULT),'QA Operator']);
$id=(int)$db->lastInsertId();
$db->prepare("INSERT INTO remote_user_credentials(user_id,password_hash,credential_version,source_mode) VALUES(?,?,7,'local_password')")->execute([$id,password_hash('synthetic-remote-fixture-only',PASSWORD_DEFAULT)]);
$db->prepare("INSERT INTO personnel(display_name,linked_user_id,job_title,active) VALUES(?,?,?,1)")->execute(['QA Operator',$id,'QA']);
$db->prepare("INSERT INTO user_capabilities(user_id,capability,enabled) VALUES(?,'orders_floor',1)")->execute([$id]);
$db->prepare("INSERT INTO user_preparation_areas(user_id,area_key) VALUES(?,'kitchen')")->execute([$id]);
function snap(PDO $db): string {
  $all=[];
  foreach(['users'=>'id','personnel'=>'id','remote_user_credentials'=>'user_id','user_capabilities'=>'user_id,capability','user_preparation_areas'=>'user_id,area_key'] as $table=>$order)
    $all[$table]=$db->query("SELECT * FROM $table ORDER BY $order")->fetchAll(PDO::FETCH_ASSOC);
  return hash('sha256',json_encode($all,JSON_THROW_ON_ERROR));
}
$before=snap($db);
$ids=['0079_cafe_staff_initial_accounts','0081_mohammad_buyer_inventory_expenses'];
$versions="'".implode("','",$ids)."'";
need((int)$db->query("SELECT COUNT(*) FROM schema_migrations WHERE version IN ($versions)")->fetchColumn()===2,'CLEAN_LEDGER_IDS');
need((int)$db->query("SELECT COUNT(*) FROM schema_migration_statements WHERE version IN ($versions) AND state='applied'")->fetchColumn()===2,'CLEAN_NOOP_JOURNAL');
 // Model already-completed historical journals using synthetic legacy hashes; no real user data.
$db->exec("UPDATE schema_migration_statements SET statement_sha256=REPEAT('a',64) WHERE version IN ($versions)");
$legacy=$db->query("SELECT * FROM schema_migration_statements WHERE version IN ($versions) ORDER BY version,ordinal_no")->fetchAll(PDO::FETCH_ASSOC);
need($core->migrations()->migrate()===[] && snap($db)===$before,'APPLIED_LEDGER_ACCOUNTS_CHANGED');
need($db->query("SELECT * FROM schema_migration_statements WHERE version IN ($versions) ORDER BY version,ordinal_no")->fetchAll(PDO::FETCH_ASSOC)===$legacy,'HISTORICAL_JOURNAL_MUTATED');
 // Model an unapplied retired seed in this disposable DB, with existing synthetic accounts.
$db->exec("DELETE FROM schema_migration_statements WHERE version IN ($versions)");
$db->exec("DELETE FROM schema_migrations WHERE version IN ($versions)");
need($core->migrations()->migrate()===$ids && snap($db)===$before,'PENDING_NOOP_ACCOUNTS_CHANGED');
need((int)$db->query('SELECT COUNT(*) FROM schema_migrations')->fetchColumn()===94,'LEDGER_COUNT');
need($core->migrations()->migrate()===[] && snap($db)===$before,'REPLAY_NOT_IDEMPOTENT');
 // Incompatible incomplete historical journal must still fail closed.
$db->exec("DELETE FROM schema_migrations WHERE version='".$ids[0]."'");
$db->exec("UPDATE schema_migration_statements SET state='running',statement_sha256=REPEAT('b',64) WHERE version='".$ids[0]."'");
$blocked=false;
try {$core->migrations()->migrate();} catch (RuntimeException $e) {$blocked=str_contains($e->getMessage(),'Unverified old data-migration journal requires recovery');}
need($blocked && snap($db)===$before,'INCOMPLETE_JOURNAL_NOT_BLOCKED');
 // Restore only the synthetic lab ledger to completed form, not operational data.
$db->exec("DELETE FROM schema_migration_statements WHERE version='".$ids[0]."'");
need($core->migrations()->migrate()===[$ids[0]] && snap($db)===$before,'FIXTURE_RECOVERY_FAILED');
need((int)$db->query('SELECT COUNT(*) FROM schema_migrations')->fetchColumn()===94,'FINAL_LEDGER_COUNT');
echo "PASS clean admin only, existing accounts/roles/password hashes/rights byte preserved, legacy completed ledger skipped, pending noops and incomplete-journal fail-closed verified (disposable MariaDB)\n";
