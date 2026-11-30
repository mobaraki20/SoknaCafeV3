import hashlib, io, json, pathlib, sys, unittest, zipfile
from local_web_tree import check_local_web_tree

def inspect(files):
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w') as z:
        for p,b in files.items(): z.writestr(p,b)
    actual={p:(hashlib.sha256(b).hexdigest(),len(b)) for p,b in files.items()}
    r={'errors':[],'not_proven':[],'release_authorized':False}
    with zipfile.ZipFile(buf) as z: check_local_web_tree(z,actual,r)
    return r

class WebTree(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with zipfile.ZipFile(sys.argv.pop(1)) as z: cls.files={p:z.read(p) for p in z.namelist() if not p.endswith('/')}
    def test_exact(self):
        r=inspect(self.files);self.assertEqual(r['errors'],[]);self.assertFalse(r['release_authorized']);self.assertTrue(r['not_proven'])
    def rejected(self, changes, code):
        f=self.files.copy();changes(f);self.assertIn(code,inspect(f)['errors'])
    def test_missing_setup(self): self.rejected(lambda f:f.pop('public/setup/api.php'),'LOCAL_WEB_TREE_REQUIRED_FILES_MISSING')
    def test_extra_file(self): self.rejected(lambda f:f.update({'extra.php':b'x'}),'LOCAL_WEB_TREE_INVENTORY_MISMATCH')
    def test_state(self): self.rejected(lambda f:f.update({'config.php':b'x'}),'LOCAL_WEB_TREE_PRIVATE_STATE_OR_AMBIGUOUS_LAYOUT')
    def test_tamper(self): self.rejected(lambda f:f.update({'public/index.php':b'x'}),'LOCAL_WEB_TREE_CANONICAL_DIGEST_MISMATCH')
    def test_version(self): self.rejected(lambda f:f.update({'VERSION.txt':b'wrong'}),'LOCAL_WEB_TREE_IDENTITY_MISMATCH')
    def test_source_pin(self):
        def mutate(f):
            n='resources/build-provenance.json';d=json.loads(f[n]);d['consolidated_source_sha256']='0'*64;f[n]=json.dumps(d).encode()
        self.rejected(mutate,'LOCAL_WEB_TREE_SOURCE_PIN_MISMATCH')
    def test_duplicate_inventory(self):
        def mutate(f):
            n='resources/local-managed-files-v1.json';d=json.loads(f[n]);d['files'].append(d['files'][0]);f[n]=json.dumps(d).encode()
        self.rejected(mutate,'LOCAL_WEB_TREE_INVENTORY_MISMATCH')
if __name__=='__main__':
    package=sys.argv[1];sys.argv=[sys.argv[0],package];suite=unittest.defaultTestLoader.loadTestsFromTestCase(WebTree);r=unittest.TextTestRunner(verbosity=2).run(suite);sys.exit(not r.wasSuccessful())
