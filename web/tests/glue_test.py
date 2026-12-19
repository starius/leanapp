"""Regression test for Emscripten's heap exports during pthread startup."""
import subprocess
import tempfile
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]

class GlueTest(unittest.TestCase):
    def check_patch(self, source):
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / 'glue.js'; script.write_text(source)
            command = ['python3', str(ROOT / 'engine/patch-web-glue.py'), str(script)]
            subprocess.run(command, check=True, capture_output=True)
            patched = script.read_text()
            subprocess.run(command, check=True, capture_output=True)
            self.assertEqual(script.read_text(), patched)
            subprocess.run(['node', str(script)], check=True, capture_output=True)

    def test_native_exports_keep_lookup_without_duplicate_aliases(self):
        self.check_patch('''
const wasmExports={l_native:()=>42,malloc:()=>7};
const aliases={}; const asmjsMangle=name=>'_'+name;
function install(){for(var[name,exportedSymbol]of Object.entries(wasmExports)){name=asmjsMangle(name);aliases[name]=exportedSymbol}}
install();
if(aliases._l_native||aliases._malloc()!==7||wasmExports.l_native()!==42)throw Error('native exports changed');
''')

    def test_got_reduction_preserves_every_function_table_index(self):
        self.check_patch('''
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
''')

    def test_only_idle_threads_are_retired_after_freeing_native_data(self):
        self.check_patch('''
const events=[],PThread={unusedWorkers:['old','new'],runningWorkers:['active']};
function __emscripten_thread_free_data(ptr){events.push('free '+ptr)}
function terminateWorker(worker){events.push('terminate '+worker)}
function returned(pthread_ptr){__emscripten_thread_free_data(pthread_ptr)}
returned(9);
if(events.join()!=='free 9,terminate old'||PThread.unusedWorkers.join()!=='new'||PThread.runningWorkers.join()!=='active')throw Error('pool lifecycle changed');
''')

    def test_heap_exports_before_shared_memory_arrives(self):
        source = '''var wasmMemory, HEAP8;
let updates = 0;
function updateMemoryViews(){updates++;HEAP8=new Int8Array(wasmMemory.buffer)}
function growMemViews(){if(wasmMemory.buffer!=HEAP8.buffer){updateMemoryViews()}}
growMemViews();
wasmMemory={buffer:new SharedArrayBuffer(16)};
growMemViews();
growMemViews();
if(updates!==1)throw new Error('heap views were not initialized exactly once');
'''
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / 'glue.js'; script.write_text(source)
            command = ['python3', str(ROOT / 'engine/patch-web-glue.py'), str(script)]
            subprocess.run(command, check=True, capture_output=True)
            patched = script.read_text()
            subprocess.run(command, check=True, capture_output=True)
            self.assertEqual(script.read_text(), patched)
            subprocess.run(['node', str(script)], check=True, capture_output=True)

    def test_interpreter_lookup_reuses_export_indices_and_preserves_thread_catchup(self):
        source = """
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
"""
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / 'glue.js'; script.write_text(source)
            command = ['python3', str(ROOT / 'engine/patch-web-glue.py'), str(script)]
            subprocess.run(command, check=True, capture_output=True)
            patched = script.read_text()
            subprocess.run(command, check=True, capture_output=True)
            self.assertEqual(script.read_text(), patched)
            subprocess.run(['node', str(script)], check=True, capture_output=True)

if __name__ == '__main__': unittest.main()
