#!/usr/bin/env python3
"""Exact QA-only patch for the already retained bridge source. No host execution."""
import argparse, base64, hashlib, json, pathlib, zlib
p=argparse.ArgumentParser()
p.add_argument("source_envelope",type=pathlib.Path)
p.add_argument("output",type=pathlib.Path)
a=p.parse_args()
H=lambda b:hashlib.sha256(b).hexdigest()
raw=zlib.decompress(base64.b64decode(a.source_envelope.read_bytes()))
assert H(raw)=="2768e47ac9c23c4592c055ff256415f5e413b04e95d5068db64fb3e0cd3aec86"
d=json.loads(raw)
s=d["RoutinePublicUpdateService.php"]
assert H(s.encode())=="34f8599fe2a5d062bf5e36db9dc0a10baa0367c57ca9811a2d579611c819a37a"
def replace(old,new):
 global s
 assert s.count(old)==1,old[:80]
 s=s.replace(old,new)
replace("        $s=$this->state();$bridge=($s['managed_tree_policy']??null)!==self::MANAGED_TREE_POLICY;$managed=$bridge?$this->legacyRecoveryDigest():$this->managedTreeDigest();$expected=trim((string)($s[$bridge?'active_managed_tree_sha256':'active_product_tree_sha256']??''));","        return $this->snapshotFromState($this->state());\n    }\n\n    private function snapshotFromState(array $s): array\n    {\n        $bridge=($s['managed_tree_policy']??null)!==self::MANAGED_TREE_POLICY;$managed=$bridge?$this->legacyRecoveryDigest():$this->managedTreeDigest();$expected=trim((string)($s[$bridge?'active_managed_tree_sha256':'active_product_tree_sha256']??''));")
replace("$this->event($s,'rollback_auto',$version,$actor,['transaction_id'=>$tx,'error_code'=>$e instanceof PublicUpdateException?$e->errorCode:'exception']);$this->save($s);","$this->event($s,'rollback_auto',$version,$actor,['transaction_id'=>$tx,'error_code'=>$e instanceof PublicUpdateException?$e->errorCode:'exception']);$this->save($s);$this->clearMaintenance();")
replace("""                $s['activation_journal']['phase']='migration_failed';
                $s['activation_journal']['migration_error']=$e instanceof PublicUpdateException?$e->errorCode:get_class($e);
                $s['activation_journal']['migration_failed_at']=gmdate('c');""","""                $s['activation_journal']=$this->failedCommitJournal($s['activation_journal'],$bridge,$e);""")
replace("    public function rollback(string $actor='local'): array","""    /** Preserve the original pre-DB phase for a code-only bridge health failure. */
    private function failedCommitJournal(array $journal,bool $bridge,Throwable $e): array
    {
        if(!$bridge)$journal['phase']='migration_failed';
        $journal['migration_error']=$e instanceof PublicUpdateException?$e->errorCode:get_class($e);
        $journal['migration_failed_at']=gmdate('c');return $journal;
    }

    public function rollback(string $actor='local'): array""")
replace("$s['active_version']=$to;$s['managed_tree_policy']=self::MANAGED_TREE_POLICY;$s['active_product_tree_sha256']=(string)$m['product_tree_sha256'];$s['active_managed_tree_sha256']=$this->legacyRecoveryDigest();unset($s['legacy_bridge_commit']);$s['previous_version']=$from;$s['pending_verification']=null;$s['activation_journal']=null;$s['staged']=null;$this->event($s,'rollback',$to,$actor,['from'=>$from,'recovery_id'=>$id]);$this->save($s);$this->clearMaintenance();$this->pruneLifecycle($id);return $this->snapshot();","""$s['active_version']=$to;$s['active_managed_tree_sha256']=$this->legacyRecoveryDigest();
        // If the restored code is the old owner, persist its own ledger contract.
        // Leaving the new policy in the old ledger makes a second bridge impossible.
        if($to===self::LEGACY_ORIGIN){unset($s['managed_tree_policy'],$s['active_product_tree_sha256'],$s['bridge_unlock_pending']);$s['lkg_recovery_id']='';}
        else{$s['managed_tree_policy']=self::MANAGED_TREE_POLICY;$s['active_product_tree_sha256']=(string)$m['product_tree_sha256'];$s['bridge_unlock_pending']=false;}
        unset($s['legacy_bridge_commit']);$s['previous_version']=$from;$s['pending_verification']=null;$s['activation_journal']=null;$s['staged']=null;$this->event($s,'rollback',$to,$actor,['from'=>$from,'recovery_id'=>$id]);$this->save($s);$this->clearMaintenance();$this->pruneLifecycle($id);return $this->snapshotFromState($s);""")
replace("$m['product_tree_sha256']=$productWant;$this->clearMaintenance();return $m;","$m['product_tree_sha256']=$productWant;return $m;")
assert H(s.encode())=="bc49d46822f5517c8be6a29f369e9733bc1bbf675a5f6438aa76d5299fc66e50"
assert not a.output.exists()
a.output.write_bytes(s.encode())
print("PASS exact QA source reconstructed, NOT INSTALL")
