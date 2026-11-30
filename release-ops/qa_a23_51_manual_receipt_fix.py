"""Apply a minimal authenticated API dispatch delta, never mutate an installed host."""
import os,sys,pathlib,hashlib
P=pathlib.Path;H=lambda b:hashlib.sha256(b).hexdigest()
assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('SOKNA_QA_DISPOSABLE')=='YES'
r=P(sys.argv[1]).resolve();assert r.name=='local' and r.is_relative_to(P(os.environ['RUNNER_TEMP']).resolve())
p=r/'public/finance/api.php';b=p.read_bytes()
assert H(b)=='370148fa2d29eb6dc16139b3733cab13f65b528e0e90d74a5ce7bbbae8c0d673'
s=b.decode();anchor="    if($action==='receipt_reprint')"
assert s.count(anchor)==1
addition=r"""    if($action==='account_preview_print'){
        $sessionId=(int)($data['session_id']??0);
        if($sessionId<1||(int)($data['expected_session_id']??0)!==$sessionId)
            WebAction::json(['success'=>false,'code'=>'account_changed','message'=>'حساب میز تغییر کرده است؛ حساب را دوباره باز کنید.'],409);
        WebAction::json(['success'=>true,'result'=>$core->settlements()->printOpenAccount(
            $sessionId,(int)($data['expected_remaining_total']??-1),(string)($data['expected_signature']??''),(string)($data['request_id']??''),$user
        )]);
    }
"""
p.write_bytes(s.replace(anchor,addition+anchor).encode())
print('PASS one-file dispatch delta',H(b),H(p.read_bytes()))
