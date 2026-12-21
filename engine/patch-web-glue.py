#!/usr/bin/env python3
"""Adapt Emscripten heap initialization and symbol lookup for Lean file workers.

Every patch must apply, or be applied already: a glue patch that an Emscripten update no longer
matches fails the build instead of producing an engine with broken pthreads or twice the memory.
--only NAME,... applies just the named patches (for tests with synthetic glue).
"""
import argparse
import re
import sys
from pathlib import Path

PATCHES = []


def patch(name, message, applied):
    """Registers a function that returns the patched glue, or None if its pattern is missing;
    `applied` is text that only the patched glue contains."""
    def register(apply):
        PATCHES.append((name, message, applied, apply))
        return apply
    return register


HEAP = 'function growMemViews(){if(wasmMemory&&(!HEAP8||wasmMemory.buffer!=HEAP8.buffer)){updateMemoryViews()}}'


@patch('heap', 'Patched Emscripten pthread heap-view initialization', HEAP)
def heap_views(s):
    pattern = r'function growMemViews\(\)\s*\{\s*if\s*\(wasmMemory\.buffer\s*!=\s*HEAP8\.buffer\)\s*\{\s*updateMemoryViews\(\);?\s*\}\s*\}'
    s, count = re.subn(pattern, lambda m: HEAP, s, count=1)
    return s if count else None


# Native Lean declarations remain in wasmExports/wasmImports for dlsym. Creating
# another alias on both the worker global and Module wastes hundreds of MB across
# the threads, and JavaScript never calls these generated Lean functions directly.
EXPORTS = 'for(var name in wasmExports){if(!Object.prototype.hasOwnProperty.call(wasmExports,name)||name.startsWith("l_"))continue;var exportedSymbol=wasmExports[name];name=asmjsMangle(name);'


@patch('exports', 'Omitted duplicate JavaScript aliases for native Lean functions', EXPORTS)
def native_aliases(s):
    exports = 'for(var[name,exportedSymbol]of Object.entries(wasmExports)){name=asmjsMangle(name);'
    return s.replace(exports, EXPORTS, 1) if exports in s else None


# Thread creation is asynchronous with PROXY_TO_PTHREAD. Keep one idle thread for
# reuse, rather than retaining every worker ever needed during initialization.
POOL = '__emscripten_thread_free_data(pthread_ptr);if(PThread.unusedWorkers.length>1){var retired=PThread.unusedWorkers.shift();terminateWorker(retired)}}'


@patch('pool', 'Bounded the idle pthread pool', POOL)
def idle_pool(s):
    returned = '__emscripten_thread_free_data(pthread_ptr)}'
    return s.replace(returned, POOL, 1) if returned in s else None


# Only 265 exports are imported through the main module's GOT, but Emscripten
# eagerly creates ~240,000 WebAssembly.Global objects in every thread. Keep the
# function table ordering intact for dlsym/pthread catch-up, and fill only slots
# which the actual Wasm imports created.
GOT = 'for(var symName in exports){if(isInternalSym(symName)){continue}var value=exports[symName];'


@patch('got', 'Avoided unused dynamic-linking globals', GOT + 'if(!GOT[symName])')
def unused_globals(s):
    return s.replace(GOT, GOT + 'if(!GOT[symName]){if(typeof value=="function")addFunction(value);continue}', 1) if GOT in s else None


# Do not allocate a quarter-million temporary [name,value] arrays in each thread.
MERGE = 'for(var sym in exports){if(!Object.prototype.hasOwnProperty.call(exports,sym))continue;var exp=exports[sym];const setImport='


@patch('merge', 'Merged exports without temporary entry arrays', MERGE)
def merge_exports(s):
    merge = 'for(var[sym,exp]of Object.entries(exports)){const setImport='
    return s.replace(merge, MERGE, 1) if merge in s else None


# Emscripten's dlsym enumerates every export for each lookup/catch-up. Lean's
# interpreter does thousands of these against a fixed, very large main module.
# Keep the export ordering required by pthread catch-up, and refresh on additions.
SYMBOL_HELPER = '''var leanWebSymbolTables=new WeakMap;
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


@patch('symbols', 'Cached Emscripten interpreter symbol indices', 'leanWebSymbolIndex(lib.exports,symbol)')
def symbol_indices(s):
    lookup = 'Object.keys(lib.exports).indexOf(symbol)'
    catchup = 'Object.keys(symDict)[symbolIndex]'
    if lookup not in s:
        return None
    return SYMBOL_HELPER + s.replace(lookup, 'leanWebSymbolIndex(lib.exports,symbol)').replace(
        catchup, 'leanWebSymbolTable(symDict,undefined,symbolIndex).keys[symbolIndex]')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('glue', type=Path, help="Emscripten's generated lean.js, patched in place")
    parser.add_argument('--only', help='comma-separated patch names: ' + ','.join(p[0] for p in PATCHES))
    args = parser.parse_args()
    names = [p[0] for p in PATCHES]
    only = args.only.split(',') if args.only else names
    if unknown := set(only) - set(names):
        parser.error(f'unknown patches: {", ".join(sorted(unknown))}')
    s = args.glue.read_text()
    missing = []
    for name, message, applied, apply in PATCHES:
        if name not in only:
            continue
        if applied in s:
            print(f'{message} (already applied): {args.glue}')
            continue
        patched = apply(s)
        if patched is None:
            missing.append(name)
            continue
        s = patched
        print(f'{message}: {args.glue}')
    if missing:
        sys.exit(f'{args.glue}: Emscripten glue patches did not apply: {", ".join(missing)}')
    args.glue.write_text(s)


if __name__ == '__main__':
    main()
