import hashlib,io,json,pathlib,subprocess,sys,zipfile
P=pathlib.Path
r=P(sys.argv[1]); side=sys.argv[2]; assert side in ('local','public')
root=P(__file__).parent
manifest=json.loads((root/'source-manifest.json').read_text())
H=lambda b:hashlib.sha256(b).hexdigest()
tree=lambda d:H(''.join(n+'\0'+H(b)+'\n' for n,b in sorted(d.items())).encode())
def unpack(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert len(z.namelist())==len(set(z.namelist())) and z.testzip() is None
        assert all(not P(n).is_absolute() and '..' not in P(n).parts and '\\' not in n for n in z.namelist())
        return {n:z.read(n) for n in z.namelist() if not n.endswith('/')}
out=r/'ops';out.mkdir()
proof=r/'proof';proof.mkdir()
records={}
for name in (['hh'] if side=='local' else ['hh','jx']):
    if name=='hh':
        raw=(r/'hh/LOCAL-231HH-N08-CONTROLLED-UNIVERSAL-INSTALLABLE.zip').read_bytes()
        assert H(raw)==manifest['baselines'][name]
        rows=unpack(unpack(raw)['artifacts/local/web.zip'])
    else:
        raw=(r/'jx/PUBLIC-35JX-UPDATE-QA-NOT-INSTALL.zip').read_bytes()
        assert H(raw)==manifest['baselines'][name]
        update=unpack(raw);m=json.loads(update['manifest.json'])
        managed={n[8:]:b for n,b in update.items() if n.startswith('payload/')}
        assert tree(managed)==m['target_managed_tree_sha256']=='020ebe96301bb7a0367f082529fcdf220fe31723c2ba0c28f44f298484faa652'
        assert {(x['path'],x['sha256'],x['size']) for x in m['files']}=={(n,H(b),len(b)) for n,b in managed.items()}
        clean=(r/'clean/PUBLIC-35JX-CLEAN-QA-NOT-INSTALL.zip').read_bytes()
        assert H(clean)=='080d62d0288afa345754bd891a0f356b437bf8839bd1c1949a2b7cebc5756cae'
        rows=unpack(clean);i=json.loads(rows.pop('tools/clean-install-identity-v1.json'))
        protected={x['path']:x['sha256'] for x in i['protected_files']}
        assert protected=={'emergency.php':'b41a7deae19becca160586401a0c4bc33150c43f811d838c5973249bbeb2c6ce','src/Emergency/EmergencyAccessService.php':'65f5c6fc92f17a5baba3965a69c7f8f2cdabfc5f0d2467240889cc48c8d5a9bb','src/Emergency/PairingSecretStore.php':'f80ae57516b365780d9830310b2921a690f7f243c97863372934272fad4f5482','src/Emergency/PublicTakeoverService.php':'948ac3beb554f5309950164eca5390342ad21681f9aa68631d7b31f0debcab45','src/Emergency/PublicUpdateException.php':'220d3808bcd2685beb27a9d520671b97f959256dc1cbbb10616383086952c306','src/Emergency/PublicUpdateService.php':'352f1d68c9c5627946afdd22382d5f5c8fe272524112b9642d96afe281e7d773'}
        assert set(rows)==set(managed)|set(protected) and all(rows[n]==b for n,b in managed.items()) and all(H(rows[n])==h for n,h in protected.items())
        assert i['managed_tree_sha256']==m['target_managed_tree_sha256'] and len(rows)==267
        # Workspace verified exact JO→JT→JW→JX manifest chain; same protected owner bytes as JO.
        records['prior_chain']={'receiver_run':47942518692,'JO_origin':'a0b0ae16c4a79b71d5e05b3f597e4415ea15843276a7fce7e987d38679dad513','JX_clean':H(clean),'JX_update':H(raw),'protected':protected}
    d=out/('local' if name=='hh' else 'public');d.mkdir()
    for n,b in rows.items():
        p=d/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
    expected={f['path']:f for f in manifest['files'] if f['group']==name}
    for n,f in expected.items():assert (H(rows[n]) if n in rows else None)==f['baseline_sha256'],n
    subprocess.run(['patch','--batch','--forward','--fuzz=0','-p1','-i',str(root.resolve()/(name+'-source.patch'))],cwd=d,check=True)
    target={p.relative_to(d).as_posix():p.read_bytes() for p in d.rglob('*') if p.is_file()}
    assert {n for n in target.keys()|rows.keys() if target.get(n)!=rows.get(n)}==set(expected)
    assert all(H(target[n])==f['target_sha256'] for n,f in expected.items())
    if name=='jx':assert all(H(target[n])==h for n,h in protected.items())
    records[name]={'paths':len(target),'source_tree':tree(target),'changed':len(expected)}
    print('PASS exact source replay',name,len(expected),'complete files',len(target))
(proof/'source.json').write_text(json.dumps({'status':'PASS_EXACT_SOURCE_REPLAY','scope':'source candidate only, not package qualification','records':records}))

d=out/'local'; f=d/'src/Runtime/RuntimeTriggerService.php'; old=f.read_bytes()
assert H(old)=='1ec9093e835f3b148e7280ffb15ac2302b2bbb1556e03cc2acd83ae3c54e7658'
a=b"// An abandoned relay tick never finished its worker. Treat only this"
z=b"$normalized['trigger_key']==='public.relay_sync'&&$interrupted"
assert old.count(a)==old.count(z)==1
new=old.replace(a,b"// An abandoned relay or maintenance tick never finished its worker. Treat only this").replace(z,b"in_array($normalized['trigger_key'],['public.relay_sync','maintenance.health'],true)&&$interrupted")
old_lock=b"$lockName=$this->lockName($requestId);if(!$this->acquireLock($lockName))continue;"
new_lock=b"$lockName=$this->lockName($requestId);\n            // MariaDB named locks are reentrant on their owning connection.\n            // Maintenance must not recover its own running receipt (or any live owner).\n            $held=$this->pdo->prepare('SELECT IS_USED_LOCK(?)');$held->execute([$lockName]);\n            if($held->fetchColumn()!==null||!$this->acquireLock($lockName))continue;"
assert new.count(old_lock)==1
new=new.replace(old_lock,new_lock)
assert H(new)=='404971503c6dbebf88e8ba0425c52f41f0f1bb39a8c3db0020b0bde428891358'
f.write_bytes(new)
records['runtime_repair']={'path':str(f.relative_to(d)),'before':H(old),'after':H(new),'local_source_tree':tree({p.relative_to(d).as_posix():p.read_bytes() for p in d.rglob('*') if p.is_file()})}
(proof/'source.json').write_text(json.dumps({'status':'PASS_EXACT_SOURCE_REPLAY','scope':'source candidate only, not package qualification','records':records}))
