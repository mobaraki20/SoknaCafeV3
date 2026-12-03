#!/usr/bin/env python3
"""Rebuild only the already pinned QA fixtures, then verify every package byte."""
import argparse, base64, hashlib, json, pathlib, subprocess, sys, zipfile
P=pathlib.Path
H=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
p=argparse.ArgumentParser();p.add_argument('hb',type=P);p.add_argument('jo',type=P);p.add_argument('envelope',type=P);p.add_argument('builder',type=P);p.add_argument('out',type=P);a=p.parse_args()
assert H(a.hb)=='25bfd1ba2bb00bdbf0ebbdb3f6c9690ef8d2e368c1f778be779bb5f7c6a854cf'
assert H(a.jo)=='a0b0ae16c4a79b71d5e05b3f597e4415ea15843276a7fce7e987d38679dad513'
a.out.mkdir();archive=a.out/'exact-source.zip';archive.write_bytes(base64.b64decode(a.envelope.read_text().strip(),validate=True));assert H(archive)=='079dfd11946cb18e710452ec018fd865a7b52328e19bf849d5940a149d842bbd'
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None
 z.extractall(a.out/'overlay')
subprocess.run([sys.executable,str(a.out/'overlay/apply_qa_delta.py'),str(a.hb),str(a.jo),str(a.out/'source')],check=True)
subprocess.run([sys.executable,str(a.builder),str(a.out/'source'),str(a.jo),str(archive),str(a.out/'fixture')],check=True)
expected={'local-web':'419e9c04a63b33a80487d9bcb6e8292de682d8a66012f2b5ffe633be23f48276','bridge':'686a12b5ca97f0d6e6aa8de6973e3f541695b0b237efbed0216e6e8cbb4e1c5b','successor':'47bd21f45b96baabf137e7e2c86c8d6d706c24b52eef28c7f20b33a0036650bd'}
for n,h in expected.items():
 f=a.out/'fixture'/(n+'-QA-NOT-INSTALL.zip');assert H(f)==h,(n,H(f));print('PASS immutable package',n,h)
print('PASS exact previously tested source and all three package bytes')
