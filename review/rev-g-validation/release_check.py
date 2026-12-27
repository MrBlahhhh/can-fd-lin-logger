"""Compare rebuilt ZIP content against committed Rev G. Run after gen/quote.py."""
from io import BytesIO
from pathlib import Path
import re
from zipfile import ZipFile
import csv
def norm(v):
    return re.sub(rb'20\d\d-\d\d-\d\d[T ]\d\d:\d\d:\d\d(?:[+-]\d\d:\d\d)?',b'TIMESTAMP',v)
def read(z,s):
    return list(csv.DictReader(z.read(s+'.csv').decode().splitlines()))
versions={}
files=sorted(Path('release/Rev-G').glob('*.zip'))
assert len(files)==2
for p in files:
 with ZipFile(p) as a, ZipFile(Path('.build')/p.name) as b:
    assert a.testzip() is None and b.testzip() is None
    assert sorted(a.namelist())==sorted(b.namelist())
    assert not [n for n in a.namelist() if n!='Gerbers.zip' and a.read(n)!=b.read(n)]
    assert a.read('COST.md')==Path('review/COST.md').read_bytes()
    c,bom=read(a,'CPL'),read(a,'BOM')
    refs={r['Designator'] for r in c}
    assert len(refs)==len(c) and refs=={r for row in bom for r in row['Designator'].split(',')}
    def contents(z):
        with ZipFile(BytesIO(z.read('Gerbers.zip'))) as board:
            assert board.testzip() is None and len(board.namelist())==12
            return {n:norm(board.read(n)) for n in board.namelist()}
    source=contents(a)
    assert contents(b)==source
    print(p,len(refs),'placements',len(bom),'BOM lines',len(source),'CAM files verified')
    versions['U3' in refs]=(refs,source)
x,y=versions[True],versions[False]
assert x[0]-y[0]=={'U3'} and not y[0]-x[0]
diff=[n for n in x[1] if x[1][n]!=y[1][n]]
assert len(diff)==1 and diff[0].endswith('.gtp')
print('Only differing manufacturing layer',diff)
