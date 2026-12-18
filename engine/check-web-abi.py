#!/usr/bin/env python3
"""Reject native extern arities which disagree with Lean's generated C declarations."""
import argparse
import re
import sys
from pathlib import Path
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('source', type=Path)
parser.add_argument('objects', type=Path)
args=parser.parse_args()
root=args.source;tmp=args.objects
errors=0
c={}
pat=re.compile(r'^(?:lean_object\*|uint8_t|uint16_t|uint32_t|uint64_t|int64_t|size_t|double|float|void\*)\s+(lean_\w+)\(([^;{}\n]*)\);',re.M)
for p in tmp.rglob('*.c'):
 for name,args in pat.findall(p.read_text()): c.setdefault(name,set()).add(args)
def arity(args):
 if args.strip() in ('','void'):return 0
 depth=0;count=1
 for ch in args:
  if ch=='(':depth+=1
  elif ch==')':depth-=1
  elif ch==',' and depth==0:count+=1
 return count
n=0
for p in root.rglob('*.cpp'):
 s=p.read_text()
 for m in re.finditer(r'extern "C"\s+(?:LEAN_EXPORT\s+)?[^\n(;{}]*?\b(lean_\w+)\s*\(',s):
  name=m[1]
  if name not in c:continue
  start=m.end();end=start;depth=1
  while depth:
   if s[end]=='(':depth+=1
   elif s[end]==')':depth-=1
   end+=1
  if not s[end:].lstrip().startswith('{'):continue
  native=arity(s[start:end-1]); cc={arity(a) for a in c[name]};n+=1
  if cc!={native}:
   errors+=1
   print(p.relative_to(root),name,repr(s[start:end-1]),'generated:',c[name],file=sys.stderr)
print('Checked native definitions:',n)

sys.exit(1 if errors else 0)
