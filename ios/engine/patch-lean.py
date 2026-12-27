#!/usr/bin/env python3
"""Patch a copy of Lean's C++ runtime for an engine inside an app's own process (iOS).

  patch-lean.py SRC    SRC: the src/ folder of the package lean-c (a writable copy)

The stock runtime expects a process per file worker, which it may end at any time. Here:

- The libraries' files are parts of a few large files, which the engine maps (images.cpp): the
  module loader and file metadata look there first.
- Every IO.Ref that exists after Lean's initialization is remembered, and gets its value back
  before the next worker starts: the refs hold the registered attributes, parsers and environment
  extensions, which the imports of a worker add to.
- Nothing that a worker imports is marked persistent, so that it is freed with the worker.
- Ending the process ends the worker instead. A worker that does not stop is given up: its
  threads leave by an exception (lo_abandoned) at the runtime's checkpoints.

Each replacement must match exactly once: a new Lean version that moves a target fails the build.
"""
import re
import sys
from pathlib import Path

root = Path(sys.argv[1])


def patch(path, *replacements):
    file = root / path
    text = file.read_text()
    for old, new in replacements:
        if text.count(old) != 1:
            sys.exit(f"{path}: {text.count(old)} matches instead of one for {old!r}")
        text = text.replace(old, new)
    file.write_text(text)


HOOKS = '#include "hooks.h"\n'

patch("runtime/io.cpp",
      ("#include <uv.h>\n", '#include "uv.h"\n#include <unordered_map>\n' + HOOKS),
      # every ref of Lean's initialization is remembered
      ("""extern "C" LEAN_EXPORT obj_res lean_st_mk_ref(obj_arg a) {
""", """static std::unordered_map<object *, object *> * g_initial_refs = new std::unordered_map<object *, object *>();
static bool g_initial_refs_saved = false;
static mutex * g_initial_refs_mutex = new mutex();

// called when a ref is freed
extern "C" LEAN_EXPORT void lean_offline_forget_ref(object * ref) {
    if (g_initial_refs_saved) return;
    lock_guard<mutex> lock(*g_initial_refs_mutex);
    g_initial_refs->erase(ref);
}

extern "C" LEAN_EXPORT obj_res lean_st_mk_ref(obj_arg a) {
"""),
      ("""    o->m_value = a;
    return (lean_object*)o;
}

static inline atomic<object*> * mt_ref_val_addr(object * o) {
    return reinterpret_cast<atomic<object*> *>(&(lean_to_ref(o)->m_value));
}
""", """    o->m_value = a;
    if (!g_initial_refs_saved) {
        lock_guard<mutex> lock(*g_initial_refs_mutex);
        (*g_initial_refs)[(lean_object*)o] = nullptr;
    }
    return (lean_object*)o;
}

static inline atomic<object*> * mt_ref_val_addr(object * o) {
    return reinterpret_cast<atomic<object*> *>(&(lean_to_ref(o)->m_value));
}

extern "C" LEAN_EXPORT void lean_offline_save_refs() {
    for (auto it = g_initial_refs->begin(); it != g_initial_refs->end();) {
        object * value = lean_to_ref(it->first)->m_value;
        if (!value) { it = g_initial_refs->erase(it); continue; }
        mark_persistent(value);
        (it++)->second = value;
    }
    // what is not reachable from a global constant may still be freed: only the rest is kept
    for (auto it = g_initial_refs->begin(); it != g_initial_refs->end();) {
        if (lean_is_persistent(it->first)) it++;
        else it = g_initial_refs->erase(it);
    }
    g_initial_refs_saved = true;
}

extern "C" LEAN_EXPORT void lean_offline_restore_refs() {
    for (auto & [ref, value] : *g_initial_refs) {
        object * old = mt_ref_val_addr(ref)->exchange(value);
        if (old && old != value) dec(old);
    }
}
"""),
      ("""lean_io_exit(uint8_t code) {
""", """lean_io_exit(uint8_t code) {
    lo_lean_exit(code);
"""),
      ("""lean_io_force_exit(uint8_t code) {
""", """lean_io_force_exit(uint8_t code) {
    lo_lean_exit(code);
"""),
      ("""lean_runtime_mark_persistent(obj_arg a) {
    lean_mark_persistent(a);
""", """lean_runtime_mark_persistent(obj_arg a) {
    // not persistent: a worker's environment is freed when the worker ends
"""),
      )

patch("runtime/interrupt.cpp",
      ('#include "lean/lean.h"\n', '#include "lean/lean.h"\n' + HOOKS),
      ("""void check_system(char const * component_name, bool do_check_interrupted) {
""", """void check_system(char const * component_name, bool do_check_interrupted) {
    lo_check_abandoned();
"""))

patch("runtime/object.cpp",
      ("""    case LeanRef:
        if (object * v = lean_to_ref(o)->m_value) dec(v, todo);
""", """    case LeanRef:
        lean_offline_forget_ref(o);
        if (object * v = lean_to_ref(o)->m_value) dec(v, todo);
"""),
      ("namespace lean {\n", 'extern "C" void lean_offline_forget_ref(lean_object * ref);\nnamespace lean {\n'),
      ("LEAN_THREAD_PTR(lean_task_object, g_current_task_object);\n",
       "}\n" + HOOKS + "namespace lean {\nLEAN_THREAD_PTR(lean_task_object, g_current_task_object);\n"),
      ("""        reset_heartbeat();
        object * v = nullptr;
        {
            scoped_current_task_object scope_cur_task(t);
            object * c = imp->m_closure;
            imp->m_closure = nullptr;
            lock.unlock();
            v = lean_apply_1(c, box(0));
""", """        // a worker that is given up starts no more tasks: who waits for them is given up too
        if (lo_abandon) return;
        reset_heartbeat();
        object * v = nullptr;
        {
            scoped_current_task_object scope_cur_task(t);
            object * c = imp->m_closure;
            imp->m_closure = nullptr;
            lock.unlock();
            try {
                v = lean_apply_1(c, box(0));
            } catch (lo_abandoned const &) {
                lock.lock();
                return;
            }
"""),
      ("""        m_task_finished_cv.wait(lock, [&]() { return t->m_value != nullptr; });
        if (in_pool) {
            m_max_std_workers--;
        }
""", """        m_task_finished_cv.wait(lock, [&]() { return t->m_value != nullptr || lo_abandon; });
        if (in_pool) {
            m_max_std_workers--;
        }
        if (t->m_value == nullptr) throw lo_abandoned();
"""),
      ("""            if (object * t = wait_any_check(task_list))
                return t;
            m_task_finished_cv.wait(lock);
""", """            if (object * t = wait_any_check(task_list))
                return t;
            lo_check_abandoned();
            m_task_finished_cv.wait(lock);
"""),
      ("""    bool shutting_down() const {
""", """    void wake() {
        unique_lock<mutex> lock(m_mutex);
        m_queue_cv.notify_all();
        m_task_finished_cv.notify_all();
    }

    // no task runs or could be run: none will be made any more, unless by another thread
    bool idle() {
        unique_lock<mutex> lock(m_mutex);
        return m_queues_size == 0 && m_num_dedicated_workers == 0 && m_idle_std_workers == m_std_workers.size();
    }

    bool shutting_down() const {
"""),
      # who stops a worker does not want what its tasks would still do
      ("|| g_task_manager->shutting_down();", "|| g_task_manager->shutting_down() || lo_stopping;"),
      ("""extern "C" LEAN_EXPORT void lean_init_task_manager() {
""", """extern "C" LEAN_EXPORT void lean_offline_wake_tasks() {
    if (g_task_manager) g_task_manager->wake();
}

extern "C" LEAN_EXPORT bool lean_offline_tasks_idle() {
    return !g_task_manager || g_task_manager->idle();
}

extern "C" LEAN_EXPORT void lean_init_task_manager() {
"""))

# how many of Lean's threads there are, up to the end of what they do as they end
patch("runtime/thread.cpp",
      ("namespace lean {\n", HOOKS + "std::atomic<int> lo_threads { 0 };\nnamespace lean {\n"),
      ("""        stack_guard guard;
        thread_main(p);
        return nullptr;
""", """        {
            stack_guard guard;
            thread_main(p);
        }
        lo_threads--;
        return nullptr;
"""),
      ("""        if (int err = pthread_create(&m_thread, &m_attr, _main, f.get()); err != 0) {
""", """        lo_threads++;
        if (int err = pthread_create(&m_thread, &m_attr, _main, f.get()); err != 0) {
            lo_threads--;
"""))

patch("library/ir_interpreter.cpp",
      ("""                object * o = io_result_get_value(r);
                mark_persistent(o);
                dec_ref(r);
""", """                object * o = io_result_get_value(r);
                mark_mt(o);  // not persistent: lean_offline_reset_interpreter frees it
                inc(o);
                dec_ref(r);
"""),
      ("""void initialize_ir_interpreter() {
""", """extern "C" LEAN_EXPORT void lean_offline_reset_interpreter() {
    std::unique_lock<std::shared_mutex> lock(*ir::g_native_symbol_cache_mutex);
    for (auto & entry : *ir::g_init_globals) dec(entry.second);
    ir::g_init_globals->clear();
    ir::g_native_symbol_cache->clear();
}

void initialize_ir_interpreter() {
"""))

patch("library/module.cpp",
      ("""extern "C" LEAN_EXPORT object * lean_compacted_region_read(""", "}\n" + HOOKS + """namespace lean {
extern "C" LEAN_EXPORT object * lean_compacted_region_read("""),
      ("""        std::vector<region_view> dep_regions = extract_dep_regions(odep_regions);
#ifdef LEAN_WINDOWS
        HANDLE h_file = CreateFile(olean_fn.c_str(), GENERIC_READ,""", """        char const * image; size_t image_size;
        if (lo_image_find(olean_fn.c_str(), &image, &image_size)) {
            // a part of a mapped image, whose pointers are right for the address it is mapped at
            olean_header const & header = *reinterpret_cast<olean_header const *>(image);
            if (image_size < sizeof(olean_header) + sizeof(object *) || header.version != 2
                || header.base_addr != reinterpret_cast<size_t>(image)
                || strncmp(header.githash, LEAN_GITHASH, sizeof(header.githash)) != 0) {
                return io_result_mk_error((sstream() << "failed to read file '" << olean_fn << "', incompatible header").str());
            }
            object * mod = *reinterpret_cast<object * const *>(image + sizeof(olean_header));
            object * pair = alloc_cnstr(0, 2, 0);
            cnstr_set(pair, 0, mod);
            cnstr_set(pair, 1, mk_compacted_region(ofname, mod, const_cast<char *>(image), header.base_addr, image_size, true));
            return io_result_mk_ok(pair);
        }
        std::vector<region_view> dep_regions = extract_dep_regions(odep_regions);
#ifdef LEAN_WINDOWS
        HANDLE h_file = CreateFile(olean_fn.c_str(), GENERIC_READ,"""),
      ("""    lean_ctor_set(region, 1, lean_box(0));
    lean_dec_ref(region);
""", """    lean_ctor_set(region, 1, lean_box(0));
    lean_dec_ref(region);
    if (lo_image_contains(buffer)) return lean_io_result_mk_ok(lean_box(0));  // stays mapped
"""))

# iOS has no system(); it is only used to start a debugger
patch("runtime/debug.cpp", ("if (system(buffer.str().c_str()) == 0) {", "if (false) {"))

# the variants without libuv (LEAN_EMSCRIPTEN): an error of Lean, not the end of the app
patch("runtime/uv/system.cpp",
      ("""    lean_uv_os_get_group() {""".strip(), "lean_uv_os_get_group(uint64_t) {"))
for file in sorted((root / "runtime/uv").glob("*.cpp")):
    if file.name == "net_addr.cpp":  # uv.h has what its variant with libuv needs
        continue
    text = file.read_text()
    text = re.sub(r"""lean_always_assert\(\s*false && \("Please build a version of Lean4 with libuv to invoke this\."\)\s*\);""",
                  'return io_result_mk_error("this function is not available in the app");', text)
    file.write_text(text)
