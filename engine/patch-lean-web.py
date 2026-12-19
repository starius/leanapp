#!/usr/bin/env python3
"""Patch the pinned Lean shell and stdio for the browser file worker."""
import argparse
from pathlib import Path
def update(path, text):
    if not path.exists() or path.read_text() != text:
        path.write_text(text)

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('source', type=Path)
parser.add_argument('--libuv-source', type=Path, help='prefetched writable libuv v1.48.0 source')
args = parser.parse_args()
root = args.source
shell = root / 'src/util/shell.cpp'
s = shell.read_text()
a = s.index('    EM_ASM(\n', s.index('extern "C" LEAN_EXPORT int lean_main'))
b = s.index('    );', a) + len('    );')
s = s[:a] + s[a:b].replace('throw new Error("The Lean command-line driver can only run under Node.js. For the embeddable WASM library, see lean_wasm.cpp.");', 'return; // Browser host prepared MEMFS and ENV.') + s[b:]
update(shell, s)
io = root / 'src/runtime/io.cpp'
s = io.read_text()
if '#include "web-stdio.h"' not in s:
    s = '#ifdef LEAN_EMSCRIPTEN\n#include <atomic>\n#include <mutex>\n#include <algorithm>\n#include <climits>\n#include <cstddef>\n#include <emscripten/threading.h>\n#endif\n' + s
    s = s.replace('namespace lean {', 'namespace lean {\n#ifdef LEAN_EMSCRIPTEN\n#include "web-stdio.h"\n#endif', 1)
    s = s.replace('usize n = std::fread(lean_sarray_cptr(res), 1, nbytes, fp);', '''usize n;
#ifdef LEAN_EMSCRIPTEN
    if (fp == stdin) n = web_read(lean_sarray_cptr(res), nbytes);
    else
#endif
    n = std::fread(lean_sarray_cptr(res), 1, nbytes, fp);''')
    s = s.replace('usize m = std::fwrite(lean_sarray_cptr(buf), 1, n, fp);', '''usize m;
#ifdef LEAN_EMSCRIPTEN
    if (fp == stdout || fp == stderr) m = web_write(fp, lean_sarray_cptr(buf), n);
    else
#endif
    m = std::fwrite(lean_sarray_cptr(buf), 1, n, fp);''')
    s = s.replace('    LEAN_IO_LOCK_FILE(fp);\n', '''#ifdef LEAN_EMSCRIPTEN
    if (fp == stdin) {
        unsigned char byte;
        while (web_read(&byte, 1)) { result.push_back(byte); if (byte == '\\n') break; }
        return io_result_mk_ok(mk_string(result));
    }
#endif
    LEAN_IO_LOCK_FILE(fp);
''', 1)
    s = s.replace('usize m = std::fwrite(lean_string_cstr(s), 1, n, fp);', '''usize m;
#ifdef LEAN_EMSCRIPTEN
    if (fp == stdout || fp == stderr) m = web_write(fp, reinterpret_cast<unsigned char const *>(lean_string_cstr(s)), n);
    else
#endif
    m = std::fwrite(lean_string_cstr(s), 1, n, fp);''')
    update(io, s)
update(root / 'src/runtime/web-stdio.h', Path(__file__).with_name('web-stdio.h').read_text())

cmake = root / 'src/CMakeLists.txt'
s = cmake.read_text()
s = s.replace('set(LIBUV_EMSCRIPTEN_FLAGS "${EMSCRIPTEN_SETTINGS}")',
              'set(LIBUV_EMSCRIPTEN_FLAGS "${EMSCRIPTEN_SETTINGS} ${CMAKE_C_FLAGS}")')
# Nix supplies this source by hash. Keep the ordinary Git-based build as the fallback.
if 'if(LEAN_WEB_LIBUV_SOURCE)' not in s:
    start = s.index('  ExternalProject_Add(\n    libuv\n')
    end = s.index('\n  set(LIBUV_INCLUDE_DIRS', start)
    original = s[start:end]
    local = '''  if(LEAN_WEB_LIBUV_SOURCE)
    ExternalProject_Add(libuv
      PREFIX libuv SOURCE_DIR "${LEAN_WEB_LIBUV_SOURCE}"
      DOWNLOAD_COMMAND "" UPDATE_COMMAND "" PATCH_COMMAND ""
      CMAKE_ARGS
        -DCMAKE_BUILD_TYPE=Release -DLIBUV_BUILD_TESTS=OFF -DLIBUV_BUILD_SHARED=OFF -DCMAKE_AR=${CMAKE_AR}
        -DCMAKE_TOOLCHAIN_FILE=${CMAKE_TOOLCHAIN_FILE} -DCMAKE_POSITION_INDEPENDENT_CODE=ON
        -DCMAKE_C_FLAGS=${LIBUV_EMSCRIPTEN_FLAGS}
      BUILD_IN_SOURCE ON INSTALL_COMMAND "")
  else()
'''
    s = s[:start] + local + original + '\n  endif()' + s[end:]
    # The include/archive locations also have to name the supplied source directory.
    s = s.replace('  set(LIBUV_INCLUDE_DIRS "${CMAKE_BINARY_DIR}/libuv/src/libuv/include")\n'
                  '  set(LIBUV_LDFLAGS "${CMAKE_BINARY_DIR}/libuv/src/libuv/libuv.a")',
                  '''  if(LEAN_WEB_LIBUV_SOURCE)
    set(LIBUV_INCLUDE_DIRS "${LEAN_WEB_LIBUV_SOURCE}/include")
    set(LIBUV_LDFLAGS "${LEAN_WEB_LIBUV_SOURCE}/libuv.a")
  else()
    set(LIBUV_INCLUDE_DIRS "${CMAKE_BINARY_DIR}/libuv/src/libuv/include")
    set(LIBUV_LDFLAGS "${CMAKE_BINARY_DIR}/libuv/src/libuv/libuv.a")
  endif()''')
update(cmake, s)
if args.libuv_source:
    cmake = args.libuv_source / 'CMakeLists.txt'
    s = cmake.read_text()
    marker = 'if(CMAKE_SYSTEM_NAME STREQUAL "Emscripten")'
    if marker not in s:
        s = s.replace('if(CMAKE_SYSTEM_NAME STREQUAL "Linux")',
                      marker + '\n  list(APPEND uv_sources src/unix/no-proctitle.c)\nendif()\n\n'
                      'if(CMAKE_SYSTEM_NAME STREQUAL "Linux")', 1)
        update(cmake, s)

system = root / 'src/runtime/uv/system.cpp'
s = system.read_text().replace('lean_uv_os_get_group() {', 'lean_uv_os_get_group(uint64_t) {')
update(system, s)

# Native calling conventions tolerate these old erased-Unit/IO-world arities.
# WebAssembly requires the declarations emitted by Lean and C++ definitions to agree.
abi = {
    'runtime/memory.cpp': [('lean_internal_get_default_max_memory()', 'lean_internal_get_default_max_memory(lean_object *)')],
    'runtime/interrupt.cpp': [('lean_internal_get_default_max_heartbeat()', 'lean_internal_get_default_max_heartbeat(lean_object *)')],
    'runtime/io.cpp': [('lean_io_create_tempfile(lean_object * /* w */)', 'lean_io_create_tempfile()'),
                       ('lean_io_create_tempdir(lean_object * /* w */)', 'lean_io_create_tempdir()')],
    'library/ir_interpreter.cpp': [('lean_run_init(object * env, object * opts, object * decl, object * init_decl, object *)',
                                   'lean_run_init(object * env, object * opts, object * decl, object * init_decl)')],
    'library/module.cpp': [('lean_compacted_region_save(b_obj_arg ofname, b_obj_arg mod, b_obj_arg odata,\n                                                           b_obj_arg odep_regions, obj_arg oprev,\n                                                           uint8 allow_closures_u8, object *)',
                            'lean_compacted_region_save(b_obj_arg ofname, b_obj_arg mod, b_obj_arg odata,\n                                                           b_obj_arg odep_regions, obj_arg oprev,\n                                                           uint8 allow_closures_u8)'),
                           ('lean_compacted_region_read(b_obj_arg ofname, b_obj_arg odep_regions, object *)',
                            'lean_compacted_region_read(b_obj_arg ofname, b_obj_arg odep_regions)'),
                           ('lean_compacted_region_free(obj_arg region, object *)', 'lean_compacted_region_free(obj_arg region)')],
}
for relative, replacements in abi.items():
    path = root / 'src' / relative
    text = path.read_text()
    for old, new in replacements:
        assert old in text or new in text, f'Lean extern changed: {old}'
        text = text.replace(old, new)
    update(path, text)

# A browser module has a virtual executable path, used to locate its installed libraries.
io = root / 'src/runtime/io.cpp'
s = io.read_text()
s = s.replace('char* appPath = reinterpret_cast<char*>(EM_ASM_INT({',
              'char* appPath = reinterpret_cast<char*>(EM_ASM_PTR({')
s = s.replace('return io_result_mk_error("no Lean executable file exists in WASM outside of Node.js");',
              'return io_result_mk_ok(mk_string("/content/bin/lean"));')
s = s.replace('return io_result_mk_ok(mk_string("/bin/lean"));',
              'return io_result_mk_ok(mk_string("/content/bin/lean"));')
update(io, s)

# Emscripten now implements libc's environment correctly, including pthreads.
# The old JS ENV lookup reads a different object in every pthread and truncates
# pointers to 32 bits. Use the shared libc environment installed by the owner.
s = io.read_text()
if 'HACK(WN): getenv' in s:
    start = s.index('#if defined(LEAN_EMSCRIPTEN)', s.index('obj_res lean_io_getenv('))
    end = s.index('#endif', start) + len('#endif')
    s = s[:start] + '''    char * val = std::getenv(env_var_str);
    if (val) return mk_option_some(mk_string(val));
    return mk_option_none();''' + s[end:]
    update(io, s)
