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


def patch(name, message, substitutions, prefix=''):
    """Registers a patch: `substitutions` are (pattern, replacement, how) with how 'one' (the
    pattern must occur exactly once) or 'all' (at least once, every occurrence replaced); a
    pattern is text or a compiled regular expression. `prefix` is code put before the glue.
    The glue counts as patched only when it holds every replacement (each 'one' exactly once,
    and no 'all' pattern is left) and the prefix, never because of some similar text."""
    PATCHES.append((name, message, substitutions, prefix))


def occurrences(pattern, s):
    return len(pattern.findall(s)) if isinstance(pattern, re.Pattern) else s.count(pattern)


def applied(substitutions, prefix, s):
    """True if patched, False if not at all; a partly patched glue is an error."""
    # an 'all' pattern must be gone everywhere; its replacements do not contain it
    found = [s.count(new) == 1 if how == 'one' else new in s and not occurrences(old, s)
             for old, new, how in substitutions]
    if prefix: found.append(s.startswith(prefix))
    if all(found): return True
    if any(s.count(new) for _, new, _ in substitutions) or (prefix and prefix in s):
        raise ValueError('partly applied or applied twice')
    return False


def apply(substitutions, prefix, s):
    for pattern, new, how in substitutions:
        count = occurrences(pattern, s)
        if count == 0 or (how == 'one' and count > 1):
            raise ValueError(f'{count} matches for {getattr(pattern, "pattern", pattern)!r}')
        if isinstance(pattern, re.Pattern): s = pattern.sub(lambda m: new, s)
        else: s = s.replace(pattern, new)
    return prefix + s


patch('heap', 'Patched Emscripten pthread heap-view initialization', [(
    re.compile(r'function growMemViews\(\)\s*\{\s*if\s*\(wasmMemory\.buffer\s*!=\s*HEAP8\.buffer\)\s*\{\s*updateMemoryViews\(\);?\s*\}\s*\}'),
    'function growMemViews(){if(wasmMemory&&(!HEAP8||wasmMemory.buffer!=HEAP8.buffer)){updateMemoryViews()}}', 'one')])

# Native Lean declarations remain in wasmExports/wasmImports for dlsym. Creating
# another alias on both the worker global and Module wastes hundreds of MB across
# the threads, and JavaScript never calls these generated Lean functions directly.
patch('exports', 'Omitted duplicate JavaScript aliases for native Lean functions', [(
    'for(var[name,exportedSymbol]of Object.entries(wasmExports)){name=asmjsMangle(name);',
    'for(var name in wasmExports){if(!Object.prototype.hasOwnProperty.call(wasmExports,name)||name.startsWith("l_"))continue;var exportedSymbol=wasmExports[name];name=asmjsMangle(name);', 'one')])

# Thread creation is asynchronous with PROXY_TO_PTHREAD. Keep one idle thread for
# reuse, rather than retaining every worker ever needed during initialization.
patch('pool', 'Bounded the idle pthread pool', [(
    '__emscripten_thread_free_data(pthread_ptr)}',
    '__emscripten_thread_free_data(pthread_ptr);if(PThread.unusedWorkers.length>1){var retired=PThread.unusedWorkers.shift();terminateWorker(retired)}}', 'one')])

# Only 265 exports are imported through the main module's GOT, but Emscripten
# eagerly creates ~240,000 WebAssembly.Global objects in every thread. Keep the
# function table ordering intact for dlsym/pthread catch-up, and fill only slots
# which the actual Wasm imports created.
GOT = 'for(var symName in exports){if(isInternalSym(symName)){continue}var value=exports[symName];'
patch('got', 'Avoided unused dynamic-linking globals', [(
    GOT, GOT + 'if(!GOT[symName]){if(typeof value=="function")addFunction(value);continue}', 'one')])

# Do not allocate a quarter-million temporary [name,value] arrays in each thread.
patch('merge', 'Merged exports without temporary entry arrays', [(
    'for(var[sym,exp]of Object.entries(exports)){const setImport=',
    'for(var sym in exports){if(!Object.prototype.hasOwnProperty.call(exports,sym))continue;var exp=exports[sym];const setImport=', 'one')])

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
patch('symbols', 'Cached Emscripten interpreter symbol indices', [
    ('Object.keys(lib.exports).indexOf(symbol)', 'leanWebSymbolIndex(lib.exports,symbol)', 'all'),
    ('Object.keys(symDict)[symbolIndex]', 'leanWebSymbolTable(symDict,undefined,symbolIndex).keys[symbolIndex]', 'all'),
], prefix=SYMBOL_HELPER)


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
    failed = []
    for name, message, substitutions, prefix in PATCHES:
        if name not in only:
            continue
        try:
            if applied(substitutions, prefix, s):
                print(f'{message} (already applied): {args.glue}')
                continue
            s = apply(substitutions, prefix, s)
            assert applied(substitutions, prefix, s), 'the result does not read as applied'
        except (ValueError, AssertionError) as error:
            failed.append(f'{name} ({error})')
            continue
        print(f'{message}: {args.glue}')
    if failed:
        sys.exit(f'{args.glue}: Emscripten glue patches did not apply: {"; ".join(failed)}')
    args.glue.write_text(s)


if __name__ == '__main__':
    main()
