#!/usr/bin/env python3
"""Idempotent source patches needed to cross-compile Lean for Android.

1. stdlib.make.in: let the build supply a LEAN_CC wrapper (Lake calls $LEAN_CC
   directly, so the NDK --target/--sysroot must be baked into an executable).
2. util/shell.cpp (part of libleanshared): disable bionic heap pointer tagging.
   The manifest flag `allowNativeHeapPointerTagging=false` only covers the app
   process, not the engine processes it executes; Lean stores pointers in ways
   that do not preserve the tag byte, and bionic's free() aborts on a mismatch.
   Disabling tagging later is safe: bionic then accepts previously tagged pointers.
"""
import sys
from pathlib import Path

root = Path(sys.argv[1])

mk = root / "src" / "stdlib.make.in"
s = mk.read_text()
if "LEAN_CC_EXE" not in s:
    old = 'ifeq "${USE_LAKE}" "ON"\n  export LEAN_CC=${CMAKE_C_COMPILER}'
    new = ('ifneq "${LEAN_CC_EXE}" ""\n  export LEAN_CC=${LEAN_CC_EXE}\n'
           'else ifeq "${USE_LAKE}" "ON"\n  export LEAN_CC=${CMAKE_C_COMPILER}')
    assert old in s, "stdlib.make.in changed shape"
    mk.write_text(s.replace(old, new, 1))
    print("patched", mk)

shell = root / "src" / "util" / "shell.cpp"
s = shell.read_text()
marker = "LEAN_ANDROID_TAGGING"
if marker not in s:
    s += r'''
// LEAN_ANDROID_TAGGING: see engine/patch-lean-sources.py
#if defined(__ANDROID__)
#include <malloc.h>
// Runs after libc's own initialization (which would undo an earlier call, e.g. from
// .preinit_array) and before any other static initializer of the Lean runtime.
__attribute__((constructor(101))) static void lean_android_disable_heap_tagging() {
    mallopt(-204 /* M_BIONIC_SET_HEAP_TAGGING_LEVEL */, 0 /* M_HEAP_TAGGING_LEVEL_NONE */);
}
#endif
'''
    shell.write_text(s)
    print("patched", shell)
