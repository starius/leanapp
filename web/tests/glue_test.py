"""Regression tests for the Emscripten glue patches, on synthetic glue snippets."""
import subprocess
import tempfile
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
PATCH = ['python3', str(ROOT / 'engine/patch-web-glue.py')]

ALIASES = '''
const wasmExports={l_native:()=>42,malloc:()=>7};
const aliases={}; const asmjsMangle=name=>'_'+name;
function install(){for(var[name,exportedSymbol]of Object.entries(wasmExports)){name=asmjsMangle(name);aliases[name]=exportedSymbol}}
install();
if(aliases._l_native||aliases._malloc()!==7||wasmExports.l_native()!==42)throw Error('native exports changed');
'''
GOT = '''
const exports={internal:()=>0,l_first:()=>1,used:()=>2,l_last:()=>3,unusedGlobal:64};
const GOT={used:{value:0}}, table=[];
const isInternalSym=name=>name==='internal';
const addFunction=fn=>{table.push(fn);return table.length};
function update(){for(var symName in exports){if(isInternalSym(symName)){continue}var value=exports[symName];
 if(!GOT[symName])GOT[symName]={value:0};
 GOT[symName].value=typeof value==='function'?addFunction(value):value;
}}
update();
if(table.map(fn=>fn()).join()!=='1,2,3')throw Error('pthread function table ordering changed');
if(GOT.used.value!==2||Object.keys(GOT).join()!=='used')throw Error('unused GOT entries retained');
'''
POOL = '''
const events=[],PThread={unusedWorkers:['old','new'],runningWorkers:['active']};
function __emscripten_thread_free_data(ptr){events.push('free '+ptr)}
function terminateWorker(worker){events.push('terminate '+worker)}
function returned(pthread_ptr){__emscripten_thread_free_data(pthread_ptr)}
returned(9);
if(events.join()!=='free 9,terminate old'||PThread.unusedWorkers.join()!=='new'||PThread.runningWorkers.join()!=='active')throw Error('pool lifecycle changed');
'''
HEAP = '''var wasmMemory, HEAP8;
let updates = 0;
function updateMemoryViews(){updates++;HEAP8=new Int8Array(wasmMemory.buffer)}
function growMemViews(){if(wasmMemory.buffer!=HEAP8.buffer){updateMemoryViews()}}
growMemViews();
wasmMemory={buffer:new SharedArrayBuffer(16)};
growMemViews();
growMemViews();
if(updates!==1)throw new Error('heap views were not initialized exactly once');
'''
MERGE = '''
const exports=Object.create({inherited:0}); exports.a=1; exports.b=2;
const seen=[];
function merge(){for(var[sym,exp]of Object.entries(exports)){const setImport=()=>seen.push(sym+'='+exp);setImport()}}
merge();
if(seen.join()!=='a=1,b=2')throw Error('merged exports changed');
'''
SYMBOLS = """
function lookup(lib,symbol){return Object.keys(lib.exports).indexOf(symbol)}
function catchup(symDict,symbolIndex){return Object.keys(symDict)[symbolIndex]}
const lib={exports:{alpha:()=>1,beta:()=>2}};
let enumerations=0;
const originalKeys=Object.keys;
Object.keys=(object)=>{enumerations++;return originalKeys(object)};
if(lookup(lib,'beta')!==1||catchup(lib.exports,1)!=='beta')throw Error('index mismatch');
for(let i=0;i<1000;i++)if(lookup(lib,'alpha')!==0||lookup(lib,'missing')!==-1)throw Error('lookup mismatch');
if(enumerations!==1)throw Error('exports were enumerated again');
lib.exports.gamma=()=>3;
if(lookup(lib,'gamma')!==2||catchup(lib.exports,2)!=='gamma')throw Error('added symbol lost');
if(enumerations!==2)throw Error('added symbol did not refresh index');
Object.keys=originalKeys;
"""
SNIPPETS = {'exports': ALIASES, 'got': GOT, 'pool': POOL, 'heap': HEAP, 'merge': MERGE, 'symbols': SYMBOLS}

class GlueTest(unittest.TestCase):
    def check_patch(self, source, *options):
        """Patches, patches again (no change), and runs the result."""
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / 'glue.js'; script.write_text(source)
            command = [*PATCH, *options, str(script)]
            subprocess.run(command, check=True, capture_output=True)
            patched = script.read_text()
            self.assertNotEqual(patched, source)
            again = subprocess.run(command, check=True, capture_output=True, text=True)
            self.assertIn('already applied', again.stdout)
            self.assertEqual(script.read_text(), patched)
            subprocess.run(['node', str(script)], check=True, capture_output=True)

    def test_native_exports_keep_lookup_without_duplicate_aliases(self):
        self.check_patch(ALIASES, '--only', 'exports')

    def test_got_reduction_preserves_every_function_table_index(self):
        self.check_patch(GOT, '--only', 'got')

    def test_only_idle_threads_are_retired_after_freeing_native_data(self):
        self.check_patch(POOL, '--only', 'pool')

    def test_heap_exports_before_shared_memory_arrives(self):
        self.check_patch(HEAP, '--only', 'heap')

    def test_exports_merge_without_entry_arrays_and_skips_inherited_names(self):
        self.check_patch(MERGE, '--only', 'merge')

    def test_interpreter_lookup_reuses_export_indices_and_preserves_thread_catchup(self):
        self.check_patch(SYMBOLS, '--only', 'symbols')

    def test_every_patch_applies_by_default(self):
        # each snippet in a scope of its own, as the patches see one glue file
        self.check_patch(''.join(f'(()=>{{{source}}})();\n' for source in SNIPPETS.values()))

    def test_minified_got_code_is_patched_not_taken_as_patched(self):
        # Emscripten's own `if(!GOT[symName])` right after the pattern is not the patch
        minified = GOT.replace(';\n if(!GOT[symName])', ';if(!GOT[symName])')
        self.assertIn('var value=exports[symName];if(!GOT[symName])', minified)
        self.check_patch(minified, '--only', 'got')

    def fails(self, source, message, *options):
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / 'glue.js'; script.write_text(source)
            result = subprocess.run([*PATCH, *options, str(script)], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(message, result.stderr)
            self.assertEqual(script.read_text(), source)

    def test_symbol_lookup_needs_both_substitutions(self):
        no_catchup = SYMBOLS.replace('Object.keys(symDict)[symbolIndex]', 'Object.keys(symDict).at(symbolIndex)')
        self.fails(no_catchup, 'symbols (0 matches', '--only', 'symbols')
        no_lookup = SYMBOLS.replace('Object.keys(lib.exports).indexOf(symbol)', 'Object.keys(lib.exports).lastIndexOf(symbol)')
        self.fails(no_lookup, 'symbols (0 matches', '--only', 'symbols')

    def test_a_repeated_or_partly_patched_target_fails(self):
        self.fails(POOL + POOL.replace('returned', 'again'), 'pool (2 matches', '--only', 'pool')
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / 'glue.js'; script.write_text(SYMBOLS)
            subprocess.run([*PATCH, '--only', 'symbols', str(script)], check=True, capture_output=True)
            patched = script.read_text()
        # the helper without its call sites, e.g. after an Emscripten update reintroduced them
        self.fails(patched + "\nfunction later(lib,symbol){return Object.keys(lib.exports).indexOf(symbol)}", 'symbols (1 matches and 1 results', '--only', 'symbols')

    def patched(self, source, name):
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / 'glue.js'; script.write_text(source)
            subprocess.run([*PATCH, '--only', name, str(script)], check=True, capture_output=True)
            return script.read_text()

    def test_a_result_beside_an_unpatched_target_fails(self):
        # the GOT result contains its own pattern; a second, unpatched loop is still found
        got = self.patched(GOT, 'got')
        self.fails(got + GOT.replace('function update', 'function update2'), 'got (1 matches and 1 results', '--only', 'got')
        pool = self.patched(POOL, 'pool')
        self.fails(pool + POOL.replace('returned', 'again'), 'pool (1 matches and 1 results', '--only', 'pool')

    def test_a_repeated_result_or_helper_fails(self):
        pool = self.patched(POOL, 'pool')
        self.fails(pool + pool.replace('returned', 'again'), 'pool (0 matches and 2 results', '--only', 'pool')
        symbols = self.patched(SYMBOLS, 'symbols')
        helper = symbols[:symbols.index('\nfunction lookup')]
        self.fails(helper + symbols, 'symbols (2 helper prefixes', '--only', 'symbols')

    def test_a_patch_that_does_not_apply_fails_and_changes_nothing(self):
        source = ''.join(f'(()=>{{{s}}})();\n' for name, s in SNIPPETS.items() if name != 'pool')
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / 'glue.js'; script.write_text(source)
            result = subprocess.run([*PATCH, str(script)], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('did not apply: pool', result.stderr)
            self.assertEqual(script.read_text(), source)

if __name__ == '__main__': unittest.main()
