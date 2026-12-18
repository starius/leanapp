"""Regression test for Emscripten's heap exports during pthread startup."""
import subprocess
import tempfile
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]

class GlueTest(unittest.TestCase):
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
