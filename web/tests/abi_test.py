"""The build must reject erased-argument mismatches before accepting a browser engine."""
import subprocess
import tempfile
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]

class AbiTest(unittest.TestCase):
    def test_erased_unit_and_io_world_arguments(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'source'; objects = Path(tmp) / 'objects'
            source.mkdir(); objects.mkdir()
            native = source / 'runtime.cpp'
            native.write_text('extern "C" LEAN_EXPORT lean_obj_res lean_example() { return 0; }')
            (objects / 'Example.c').write_text('lean_object* lean_example(lean_object*);')
            command = ['python3', str(ROOT / 'engine/check-web-abi.py'), str(source), str(objects)]
            bad = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn('lean_example', bad.stderr)
            native.write_text('extern "C" LEAN_EXPORT lean_obj_res lean_example(lean_object *) { return 0; }')
            subprocess.run(command, check=True, capture_output=True)
            native.write_text('extern "C" LEAN_EXPORT lean_obj_res lean_example(lean_object *, lean_object *) { return 0; }')
            self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)

if __name__ == '__main__': unittest.main()
