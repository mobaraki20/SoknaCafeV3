"""Replay the accepted A23-29 QA recipe from pinned historical artifacts.
No product change, no install or release authorization. Exact frozen SHA or fail.
"""
import hashlib, importlib.util, json, pathlib, sys, tempfile
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
J=lambda d:(json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode()
SRC='51a3251d8bdc715f1806e36da7cf6ccc1c66a82f40d14dd29f07c1a25a122b2b'
PARENT='a632310a446fb1036c72896a6f9816a250be35a378771cf2070b84378abc6810'
BASE='a1740cb594053c85c810f1641aeba0024cc3636ffab90b994c26935018ee75f1'
def folder(root):
    return {p.relative_to(root).as_posix():p.read_bytes() for p in root.rglob('*') if p.is_file()}
def tree(d):
    return H(''.join(n+'\0'+H(v)+'\n' for n,v in sorted(d.items())).encode())
def replace_once(s,a,b):
    if s.count(a)!=1: raise ValueError('nonunique replay anchor: '+a[:100])
    return s.replace(a,b)
def main():
    B,S,D,O,R=map(P,sys.argv[1:]); O.mkdir(parents=True,exist_ok=True)
    spec=importlib.util.spec_from_file_location('prior_frozen',R)
    prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
    b=folder(B); s=folder(S)
    expected={'local':'041e6fd09737497495e3d7961ade1b5933cd62b2330687585bb3dc565e11e3d0','public':'8286ca76a9d6e22fe5cd983c1f7ce307eab1848e2eecc4d9f2d3cc07d2c337e2'}
    for c,h in expected.items(): assert tree(folder(S/c))==h,(c,'parent product tree mismatch')
    changed={p:{'before':H(b[p]) if p in b else None,'after':H(s[p])} for p in sorted(s) if b.get(p)!=s[p]}
    assert len(b)==884 and len(s)==886 and len(changed)==28 and set(b)<=set(s)
    for p in ('local/public/assets/staff-app/hall-workspace.js','public/assets/staff-app/hall-workspace.js'):
        old=s[p]; text=old.decode()
        text=replace_once(text,'finalMoney=v=>L.money(v),',"finalMoney=v=>L.money(v),payableMoney=v=>window.SoknaFinalAmountCurrency?.format(v,root.dataset.finalAmountRial==='1')??(root.dataset.finalAmountRial==='1'?'—':finalMoney(v)),")
        text=replace_once(text,'${finalMoney(financial.amount)}','${payableMoney(financial.amount)}')
        new=text.encode();s[p]=new;(S/p).write_bytes(new);changed[p]={'before':H(old),'after':H(new)}
    record=json.loads((P(__file__).with_name('a23-49-qa-source-intake.json')).read_text())
    for p,delta in record['patch']['paths'].items(): assert changed[p]==delta
    manifest={'status':'QA_ONLY_NOT_INSTALL','base_archive_sha256':BASE,'parent_archive_sha256':PARENT,'base_count':884,'candidate_count':886,'changed_or_added':changed,'parent_delta':{'public/src/Maintenance/PublicMaintenanceStorage.php':changed['public/src/Maintenance/PublicMaintenanceStorage.php'],'public/src/Setup/PublicSetupService.php':{'before':'2128f1541f85d13836796f4ee1939cabed89538e947f01d3bd139e4b7aedfcc3','after':changed['public/src/Setup/PublicSetupService.php']['after']}},'full_patch_sha256':'a6a27a4f1c497a4c883ab285dd1079e7b00e8c7ac5be602ff443ae10cdc9d4f4','incremental_patch_sha256':'1066535702cf3571ba4f523337035b35436cb1ed90a782ebeedef146915bfaba','protected_unchanged_vs_A21':5,'protected_unchanged_vs_parent':6,'factory_accepted':False,'production_authorized':False,'independent_rebuild_exact':True,'syntax_changed_php_js_pass':True,'stage':'A23-49','scope':'Cumulative A23-23 plus payable-only currency display Local and Public; QA only'}
    # Preserve the historical metadata exactly for archive identity. The separate
    # intake record corrects stale parent_delta, without rewriting the original.
    metadata=J(manifest); assert H(metadata)=='f1b90be1e8f70ae394042067e0a3fa03146e5372f71b647ffa9359c3adf3efcb',H(metadata)
    readme='صرفاً سورس آزمایشی A23-23؛ بسته نصب نیست. مجوز عملیاتی ندارد.\n\nA23-49: فقط مبلغ نهایی پایین حساب میز با تنظیم ریال؛ بسته سورس آزمایشی، نه نصاب.\n'.encode()
    assert H(readme)=='d1e85c7f2101bc7437e7abbc0c585f12f8758ce8512052a34b2f524d1bb75e77'
    raw=prior.pack({'source/'+p:v for p,v in s.items()}|{'candidate-manifest.json':metadata,'README-DO-NOT-INSTALL-FA.txt':readme})
    receipt={'source_expected':SRC,'source_actual':H(raw),'exact_source':H(raw)==SRC,'factory_accepted':False,'delivery_authorized':False,'production_authorized':False}
    (O/'replay-receipt.json').write_bytes(J(receipt))
    assert H(raw)==SRC,receipt
    (O/record['source']['archive']).write_bytes(raw)
    recipe=R.read_text()
    for a,c in [(PARENT,SRC),('231gm','231gn'),('231GM','231GN'),('35jd','35je'),('35JD','35JE'),('a23-qa-20261128','a23-49-qa-20261128'),('A23-23','A23-49'),('A23-29','A23-49'),('a23-29','a23-49'),('202611280002','202611280003'),(expected['local'],'08ce309f1918a05631fef60388fe197fbe826a1dd9345d7594087c994bff42f9'),(expected['public'],'a6d143742943feb763cb9dc8cdac491366d32ac243173e3bf8e3f5e72aee2a28')]:
        assert a in recipe,a
        recipe=recipe.replace(a,c)
    with tempfile.TemporaryDirectory() as tmp:
        p=P(tmp)/'replay_recipe.py';p.write_text(recipe)
        import subprocess
        subprocess.run([sys.executable,str(p),str(B),str(S),str(D),str(O)],check=True)
    got={n:{'sha256':H((O/n).read_bytes()),'bytes':(O/n).stat().st_size} for n in record['packages']}
    receipt.update(packages_expected=record['packages'],packages_actual=got,exact_packages=got==record['packages'])
    (O/'replay-receipt.json').write_bytes(J(receipt))
    assert got==record['packages'],receipt
    print('PASS exact A23-49 source and five archive bytes; QA only')
if __name__=='__main__':main()
