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

# Native Lean declarations remain in wasmExports/wasmImports for dlsym. Creating
# another alias on both the worker global and Module wastes hundreds of MB across
# the threads, and JavaScript never calls these generated Lean functions directly.
exports = 'for(var[name,exportedSymbol]of Object.entries(wasmExports)){name=asmjsMangle(name);'
if exports in s:
    s = s.replace(exports, 'for(var name in wasmExports){if(!Object.prototype.hasOwnProperty.call(wasmExports,name)||name.startsWith("l_"))continue;var exportedSymbol=wasmExports[name];name=asmjsMangle(name);', 1)
    p.write_text(s)
    print('Omitted duplicate JavaScript aliases for native Lean functions:', p)

# Thread creation is asynchronous with PROXY_TO_PTHREAD. Keep one idle thread for
# reuse, rather than retaining every worker ever needed during initialization.
returned = '__emscripten_thread_free_data(pthread_ptr)}'
if returned in s:
    s = s.replace(returned, '__emscripten_thread_free_data(pthread_ptr);if(PThread.unusedWorkers.length>1){var retired=PThread.unusedWorkers.shift();terminateWorker(retired)}}', 1)
    p.write_text(s)
    print('Bounded the idle pthread pool:', p)

# Only 265 exports are imported through the main module's GOT, but Emscripten
# eagerly creates ~240,000 WebAssembly.Global objects in every thread. Keep the
# function table ordering intact for dlsym/pthread catch-up, and fill only slots
# which the actual Wasm imports created.
got = 'for(var symName in exports){if(isInternalSym(symName)){continue}var value=exports[symName];'
if got in s and got + 'if(!GOT[symName])' not in s:
    s = s.replace(got, got + 'if(!GOT[symName]){if(typeof value=="function")addFunction(value);continue}', 1)
    p.write_text(s)
    print('Avoided unused dynamic-linking globals:', p)

# Do not allocate a quarter-million temporary [name,value] arrays in each thread.
merge = 'for(var[sym,exp]of Object.entries(exports)){const setImport='
if merge in s:
    s = s.replace(merge, 'for(var sym in exports){if(!Object.prototype.hasOwnProperty.call(exports,sym))continue;var exp=exports[sym];const setImport=', 1)
    p.write_text(s)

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
  var indices=new Map;for(var i=0;i<keys.length;i++)indices.set(keys[i],i);
  table={keys:keys,indices:indices};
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
