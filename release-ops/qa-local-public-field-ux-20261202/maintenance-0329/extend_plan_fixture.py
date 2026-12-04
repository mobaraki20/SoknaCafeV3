#!/usr/bin/env python3
"""Extend exact earlier catalog fixture with future append-only versions."""
import pathlib as pl, shutil,sys
p=pl.Path(sys.argv[1])
def d(n):return p/n/'database/migrations'
def clone(a,b):shutil.copytree(p/a,p/b)
clone('HG','A');(d('A')/'0095_qa_independence_table.sql').write_bytes(b'CREATE TABLE qa_independence (id INT PRIMARY KEY, value INT NOT NULL) ENGINE=InnoDB;\n')
clone('A','B');(d('B')/'0096_qa_independence_column.sql').write_bytes(b'ALTER TABLE qa_independence ADD COLUMN note VARCHAR(40) NULL;\n')
clone('B','future-tampered-prefix');x=sorted(d('future-tampered-prefix').glob('*.sql'))[0];x.write_bytes(x.read_bytes()+b'\n')
clone('B','future-missing');(d('future-missing')/'0079_cafe_staff_initial_accounts.sql').unlink()
clone('B','future-rewrite');(d('future-rewrite')/'0081_mohammad_buyer_inventory_expenses.sql').write_bytes(b'SELECT 2;\n')
clone('B','B-rewrites-A');(d('B-rewrites-A')/'0095_qa_independence_table.sql').write_bytes(b'SELECT 2;\n')
