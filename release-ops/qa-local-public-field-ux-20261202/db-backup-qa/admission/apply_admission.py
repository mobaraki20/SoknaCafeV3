#!/usr/bin/env python3
"""Apply narrowly scoped request-admission integration to exact 35ju QA source.
No version or release authorization is generated; no live host is touched.
"""
from pathlib import Path
import hashlib, json, sys
root=Path(sys.argv[1]).resolve()
H=lambda b:hashlib.sha256(b).hexdigest()
expected={
 'index.php':'762ac3ddbb8e2dc7ca4e728d3feb32e6705cf4e2a02d354ca7f33af0b127b2f5',
 'src/Core/Database.php':'f7ba062ccfea8cebc80ccf6d56e70afc069833305b1b2367a34f33674d684214',
 'src/Update/RoutinePublicUpdateService.php':'bc49d46822f5517c8be6a29f369e9733bc1bbf675a5f6438aa76d5299fc66e50',
 'src/Update/EmergencyOwnerCandidate.php':'9f48e8e101efa03ca449f5d3e992d6e42ffd35f3a0a6b8b15763e731653f9a05',
 'src/Setup/PublicSetupService.php':'b9cdf3f35e182b0c0e2366c9c9bc2693f95bd3efc06977c58e3e72b1fad9e1c5',
 'setup/api.php':'537f29fc443629a0667c7447d3bbca0c7a5f12c372250833b968d15ffabd4ece',
 'setup/index.php':'c2cf32d808469f13b1f73886782468c1f3a08448e0acb2b44ea7e5e888f19a71',
 'authority-recovery.php':'af1d1d5d4a66da73d9d5c7056e018a05760ad6bae556112f671b00474597c964',
 'deployment-binding.php':'eadd6ffed594abc28ec4a8ac202d75e2a233a0ffc0f6f537fdf5de3b42eb2cda',
 'maintenance.php':'0ad3bd6201e1424c33e6e23f2d62f3bed75878ae613bd8789da71c43072cf5fa',
}
assert (root/'VERSION.txt').read_text().strip()=='3.0.0-g3.6-workspace.35ju-ui-only-qa'
for n,h in expected.items():assert H((root/n).read_bytes())==h,n
all_before={p.relative_to(root).as_posix():H(p.read_bytes()) for p in root.rglob('*') if p.is_file()}
changed={}
def edit(n,changes):
 p=root/n;s=p.read_bytes().decode('utf8')
 for old,new in changes:
  assert s.count(old)==1,(n,old)
  s=s.replace(old,new)
 changed[n]=s.encode()
C=r'\Sokna\PublicEdge\Core\PublicLifecycleAdmission'
new='src/Core/PublicLifecycleAdmission.php'
assert not (root/new).exists();changed[new]=Path(__file__).with_name('PublicLifecycleAdmission.php').read_bytes()
# Keep direct and routed Setup admission before permissions repair or service construction.
edit('index.php',[("\\Sokna\\PublicEdge\\Core\\PublicSurfacePermissions::repair(__DIR__);\n",''),
("$__soknaUpdateLock =",f"require_once $componentRoot . '/src/Core/PublicLifecycleAdmission.php';\n$__soknaUpdateLock ="),
("// Keep both canonical font URLs",f"""// Acquire the shared lifecycle lease before managed routing and authentication.
if (is_file($configPath)) {{
    if (!isset($__soknaCfg) || !is_array($__soknaCfg)) {C}::stop();
    {C}::front($__soknaCfg,$componentRoot,strtoupper((string)($_SERVER['REQUEST_METHOD']??'GET')),(string)($_SERVER['REQUEST_URI']??'/'));
}} elseif (is_file($componentRoot.'/install.lock') || is_link($configPath)) {{ {C}::stop(); }}
\\Sokna\\PublicEdge\\Core\\PublicSurfacePermissions::repair(__DIR__);

// Keep both canonical font URLs""")])
edit('src/Core/Database.php',[("use PDO;\n",f"use PDO;\n\nrequire_once __DIR__.'/PublicLifecycleAdmission.php';\nPublicLifecycleAdmission::emergencyEntry(dirname(__DIR__,2));\n"),
("        $dsn = sprintf(","        PublicLifecycleAdmission::assertDatabaseScope(trim($config->string('app.storage_dir')) ?: dirname(__DIR__,2).'/storage');\n        $dsn = sprintf(")])
for n in ('src/Update/RoutinePublicUpdateService.php','src/Update/EmergencyOwnerCandidate.php'):
 edit(n,[("    private function withSharedLifecycleLock(callable $work): mixed\n    {",f"""    private function withSharedLifecycleLock(callable $work): mixed
    {{
        require_once dirname(__DIR__).'/Core/PublicLifecycleAdmission.php';
        if ({C}::hasScope() || {C}::isHttp())
            return {C}::owner($this->storageRoot,$work);""")])
edit('setup/api.php',[("require_once dirname(__DIR__).'/src/Core/PublicSurfacePermissions.php';",f"require_once dirname(__DIR__).'/src/Core/PublicLifecycleAdmission.php';\n{C}::configured(dirname(__DIR__));\nrequire_once dirname(__DIR__).'/src/Core/PublicSurfacePermissions.php';")])
edit('setup/index.php',[("require_once $root.'/bootstrap.php';",f"require_once $root.'/src/Core/PublicLifecycleAdmission.php';{C}::configured($root);\nrequire_once $root.'/bootstrap.php';")])
# First install has no installed config. Acquire the same exclusive lock only after validating storage.
edit('src/Setup/PublicSetupService.php',[("        $db=$this->db((array)($body['db']??[]));$this->testDatabase($db,(bool)($body['create_database']??false));",f"""        if ({C}::isHttp()) {{
            if(!is_dir($storage)&&!@mkdir($storage,0700,true)&&!is_dir($storage))throw new SetupException('storage_unavailable','مسیر داده قابل ایجاد نیست.',500);
            try{{{C}::enter($storage,true,false);}}catch(\\Throwable){{throw new SetupException('public_update_maintenance','عملیات دیگری در جریان است.',503);}}
        }}
        $db=$this->db((array)($body['db']??[]));$this->testDatabase($db,(bool)($body['create_database']??false));""")])
edit('authority-recovery.php',[("$core=sokna_public_bootstrap($config);",f"{C}::admit($config,$root);\n$core=sokna_public_bootstrap($config);")])
edit('deployment-binding.php',[("    $core=sokna_public_bootstrap($config);",f"    {C}::admit($config,__DIR__);\n    $core=sokna_public_bootstrap($config);")])
edit('maintenance.php',[("    $cfg=Config::fromArray($raw);",f"    {C}::admit($raw,$root);\n    $cfg=Config::fromArray($raw);")])
# Fail if the exact source changed; write only the reviewed path allowlist.
assert set(changed)==set(expected)|{new}
for n,b in changed.items():(root/n).write_bytes(b)
after={p.relative_to(root).as_posix():H(p.read_bytes()) for p in root.rglob('*') if p.is_file()}
assert set(after)-set(all_before)=={new} and not set(all_before)-set(after)
assert {n for n in after if after[n]!=all_before.get(n)}==set(changed)
assert all(after[n]==h for n,h in all_before.items() if n.startswith(('src/Emergency/','src/Recovery/','database/migrations/')) or n in ('emergency.php','recovery.php','resources/update-trust-v1.json'))
print(json.dumps({'scope':'QA_SOURCE_OVERLAY_NOT_INSTALL','changed':{n:{'before':all_before.get(n),'after':after[n]} for n in sorted(changed)},'unchanged_migrations':sum(n.startswith('database/migrations/') and n.endswith('.sql') for n in after),'production_authorized':False},indent=2))
