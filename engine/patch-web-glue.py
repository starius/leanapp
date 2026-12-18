#!/usr/bin/env python3
"""Adapt Emscripten heap initialization and symbol lookup for Lean file workers."""
import sys
import re
from pathlib import Path
p = Path(sys.argv[1])
s = p.read_text()
pattern = r'function growMemViews\(\)\s*\{\s*if\s*\(wasmMemory\.buffer\s*!=\s*HEAP8\.buffer\)\s*\{\s*updateMemoryViews\(\);?\s*\}\s*\}'
new = 'function growMemViews(){if(wasmMemory&&(!HEAP8||wasmMemory.buffer!=HEAP8.buffer)){updateMemoryViews()}}'
s, count = re.subn(pattern, new, s, count=1)
if count:
    p.write_text(s)
    print('Patched Emscripten pthread heap-view initialization:', p)

# Emscripten's dlsym enumerates every export for each lookup/catch-up. Lean's
# interpreter does thousands of these against a fixed, very large main module.
# Keep the export ordering required by pthread catch-up, and refresh on additions.
lookup = 'Object.keys(lib.exports).indexOf(symbol)'
catchup = 'Object.keys(symDict)[symbolIndex]'
if lookup in s:
    helper = '''var leanWebSymbolTables=new WeakMap;
function leanWebSymbolTable(exports,symbol,index){
 var table=leanWebSymbolTables.get(exports);
 if(!table||(symbol!==undefined&&Object.prototype.propertyIsEnumerable.call(exports,symbol)&&!table.indices.has(symbol))||(index!==undefined&&index>=table.keys.length)){
  var keys=Object.keys(exports);
  table={keys:keys,indices:new Map(keys.map((key,i)=>[key,i]))};
  leanWebSymbolTables.set(exports,table);
 }
 return table;
}
function leanWebSymbolIndex(exports,symbol){
 if(!Object.prototype.propertyIsEnumerable.call(exports,symbol))return -1;
 return leanWebSymbolTable(exports,symbol).indices.get(symbol)??-1;
}
'''
    s = helper + s.replace(lookup, 'leanWebSymbolIndex(lib.exports,symbol)').replace(
        catchup, 'leanWebSymbolTable(symDict,undefined,symbolIndex).keys[symbolIndex]')
    p.write_text(s)
    print('Cached Emscripten interpreter symbol indices:', p)
