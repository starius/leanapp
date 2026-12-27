// Runs Lean's file worker on threads of the app's process, one worker after another.
#include <algorithm>
#include <chrono>
#include <condition_variable>
#include <cstdlib>
#include <cstring>
#include <deque>
#include <memory>
#include <mutex>
#include <string>
#include <thread>
#include <unistd.h>
#include <vector>
#ifdef __APPLE__
#include <mach/mach.h>
#include <malloc/malloc.h>
#else
#include <malloc.h>
#endif
#include <lean/lean.h>
#include "runtime/object.h"
#include "runtime/io.h"
#include "runtime/interrupt.h"
#include "runtime/stackinfo.h"
#include "runtime/thread.h"
#include "util/io.h"
#include "hooks.h"
#include "images.h"
#include "lean-offline.h"

extern "C" void lean_initialize();
extern "C" lean_object * initialize_LeanOfflineWorker(uint8_t builtin);
extern "C" lean_object * lean_offline_run_worker(lean_object * search_path, lean_object * options,
                                                 lean_object * in, lean_object * out, lean_object * err);
extern "C" void lean_init_task_manager_using(unsigned num_workers);
extern "C" void lean_finalize_task_manager();

std::atomic<bool> lo_abandon { false }, lo_stopping { false };

namespace lo {
namespace {

using std::chrono::seconds;
using steady = std::chrono::steady_clock;

struct request {
    int worker = 0;
    std::vector<std::string> bundles, lean_path, options;
    uint64_t unpacked = 0;
    std::string directory;
    std::atomic<bool> cancel { false };  // stopped, or replaced by a newer request
};

// A running worker's input and output. Its streams refer to it by its number only.
struct running {
    int worker;
    std::mutex mutex;
    std::condition_variable changed;
    std::string input;        // framed messages that Lean has not read yet
    size_t input_read = 0;
    bool input_ended = false;
    std::string output;       // what Lean wrote and is not a whole message yet
    std::string error;        // why it ended by itself
    bool ending = false;      // by itself (guarded by g_mutex, as the next two)
    bool idle = false;        // Lean does nothing any more
    bool finished = false;    // its threads are gone
    explicit running(int worker):worker(worker) {}
};

lo_callbacks g_callbacks;
std::mutex g_mutex;                       // the fields below
std::condition_variable g_changed;
std::shared_ptr<request> g_next;          // the newest request that is not started yet
std::shared_ptr<request> g_starting;      // the one that is being started or runs
std::vector<std::vector<std::string>> g_keep;
std::shared_ptr<running> g_running;

void log(std::string const & line) { if (g_callbacks.log) g_callbacks.log(g_callbacks.context, line.c_str()); }

uint64_t memory_in_use() {
#ifdef __APPLE__
    task_vm_info_data_t info;
    mach_msg_type_number_t count = TASK_VM_INFO_COUNT;
    if (task_info(mach_task_self(), TASK_VM_INFO, reinterpret_cast<task_info_t>(&info), &count) != KERN_SUCCESS) return 0;
    return info.phys_footprint;
#else
    uint64_t pages = 0, resident = 0, shared = 0;
    if (FILE * f = std::fopen("/proc/self/statm", "r")) {
        if (std::fscanf(f, "%lu %lu %lu", &pages, &resident, &shared) != 3) resident = shared = 0;
        std::fclose(f);
    }
    return (resident - shared) * static_cast<uint64_t>(::sysconf(_SC_PAGESIZE));
#endif
}
void log_memory(std::string const & when) { log(when + ": " + std::to_string(memory_in_use() >> 20) + " MB in use"); }

// === the worker's streams: closures of the type IO.FS.Stream ===

std::shared_ptr<running> running_for(lean_object * number) {
    std::lock_guard<std::mutex> lock(g_mutex);
    return g_running && lean_unbox(number) == static_cast<size_t>(g_running->worker) ? g_running : nullptr;
}

lean_object * ok(lean_object * value) { return lean_io_result_mk_ok(value); }

// Lean's messages, taken from "Content-Length: N\r\n\r\nJSON"
void write_output(lean_object * number, char const * data, size_t size) {
    std::shared_ptr<running> r = running_for(number);
    if (!r) return;
    std::lock_guard<std::mutex> lock(r->mutex);
    r->output.append(data, size);
    while (true) {
        size_t end = r->output.find("\r\n\r\n");
        if (end == std::string::npos) return;
        size_t field = r->output.find("Content-Length:");
        if (field == std::string::npos || field > end) { r->output.erase(0, end + 4); continue; }
        size_t length = std::strtoull(r->output.c_str() + field + 15, nullptr, 10);
        if (r->output.size() - (end + 4) < length) return;
        g_callbacks.message(g_callbacks.context, r->worker, r->output.data() + end + 4, length);
        r->output.erase(0, end + 4 + length);
    }
}

// up to `size` bytes of the input, up to and with the next newline if `line`; "" at the end
std::string read_input(lean_object * number, size_t size, bool line) {
    std::string result;
    while (std::shared_ptr<running> r = running_for(number)) {
        std::unique_lock<std::mutex> lock(r->mutex);
        r->changed.wait(lock, [&] { return r->input_read < r->input.size() || r->input_ended; });
        size_t available = r->input.size() - r->input_read;
        if (available == 0) return result;
        size_t n = std::min(available, size - result.size());
        bool complete = !line;
        if (line) {
            size_t newline = r->input.find('\n', r->input_read);
            if (newline != std::string::npos) { n = newline + 1 - r->input_read; complete = true; }
        }
        result.append(r->input, r->input_read, n);
        r->input_read += n;
        if (r->input_read == r->input.size()) { r->input.clear(); r->input_read = 0; }
        if (complete) return result;
    }
    return result;
}

lean_object * stream_flush(lean_object *, lean_object *) { return ok(lean_box(0)); }
lean_object * stream_is_tty(lean_object *, lean_object *) { return lean_box(0); }
lean_object * stream_read(lean_object * number, lean_object * size, lean_object *) {
    size_t n = lean_unbox_usize(size);
    lean_dec(size);
    std::string data = read_input(number, n, false);
    lean_object * bytes = lean_alloc_sarray(1, data.size(), data.size());
    std::memcpy(lean_sarray_cptr(bytes), data.data(), data.size());
    return ok(bytes);
}
lean_object * stream_get_line(lean_object * number, lean_object *) {
    std::string line = read_input(number, SIZE_MAX, true);
    return ok(lean_mk_string_from_bytes(line.data(), line.size()));
}
lean_object * stream_write(lean_object * number, lean_object * bytes, lean_object *) {
    write_output(number, reinterpret_cast<char const *>(lean_sarray_cptr(bytes)), lean_sarray_size(bytes));
    lean_dec(bytes);
    return ok(lean_box(0));
}
lean_object * stream_put_str(lean_object * number, lean_object * text, lean_object *) {
    write_output(number, lean_string_cstr(text), lean_string_size(text) - 1);
    lean_dec(text);
    return ok(lean_box(0));
}
lean_object * log_write(lean_object *, lean_object * bytes, lean_object *) {
    log(std::string(reinterpret_cast<char const *>(lean_sarray_cptr(bytes)), lean_sarray_size(bytes)));
    lean_dec(bytes);
    return ok(lean_box(0));
}
lean_object * log_put_str(lean_object *, lean_object * text, lean_object *) {
    // how Lean's worker takes the end of its input
    if (!std::strstr(lean_string_cstr(text), "Cannot read LSP message: Stream was closed")) log(lean_string_cstr(text));
    lean_dec(text);
    return ok(lean_box(0));
}

template<typename F> lean_object * closure(F * f, unsigned arity, int worker) {
    lean_object * c = lean_alloc_closure(reinterpret_cast<void *>(f), arity, 1);
    lean_closure_set(c, 0, lean_box(static_cast<size_t>(worker)));
    return c;
}
lean_object * make_stream(int worker, bool is_log) {
    lean_object * s = lean_alloc_ctor(0, 6, 0);
    lean_ctor_set(s, 0, closure(stream_flush, 2, worker));
    lean_ctor_set(s, 1, closure(stream_read, 3, worker));
    lean_ctor_set(s, 2, closure(is_log ? log_write : stream_write, 3, worker));
    lean_ctor_set(s, 3, closure(stream_get_line, 2, worker));
    lean_ctor_set(s, 4, closure(is_log ? log_put_str : stream_put_str, 3, worker));
    lean_ctor_set(s, 5, closure(stream_is_tty, 2, worker));
    return s;
}

// === the worker ===

lean_object * string_array(std::vector<std::string> const & strings, std::string const & prefix = "") {
    lean_object * a = lean_mk_empty_array();
    for (std::string const & s : strings) a = lean_array_push(a, lean_mk_string((prefix + s).c_str()));
    return a;
}

// Lean's threads need large stacks, also for its initialization
void on_lean_thread(std::function<void()> const & run) {
    lean::lthread([&] { lean::save_stack_info(false); run(); }).join();
}

void end_input(running & r) {
    std::lock_guard<std::mutex> lock(r.mutex);
    r.input_ended = true;
    r.changed.notify_all();
}

void initialize_lean() {
    static bool done = false;
    if (done) return;
    done = true;
    auto start = steady::now();
    on_lean_thread([] {
        lean_initialize();
        lean_object * r = initialize_LeanOfflineWorker(1);
        if (lean_io_result_is_error(r)) lean_io_result_show_error(r);
        lean_dec_ref(r);
        lean::io_mark_end_initialization();
        lean_offline_save_refs();
    });
    log("Lean initialized in " + std::to_string(std::chrono::duration<double>(steady::now() - start).count()) + " s");
    log_memory("Lean initialized");
}

// Lean's tasks may make others: waits until nothing is left to do
void wait_for_tasks() {
    while (!lean_offline_tasks_idle()) std::this_thread::sleep_for(std::chrono::milliseconds(2));
}

// Runs a worker until it ends, on a thread of its own
void run_worker(std::shared_ptr<request> const & q, std::shared_ptr<running> const & r) {
    on_lean_thread([&] {
        // iPhones have two fast cores
        lean_init_task_manager_using(std::clamp(std::thread::hardware_concurrency(), 1u, 4u));
        std::string failure;
        try {
            lean_object * result = lean_offline_run_worker(
                string_array(q->lean_path, content_root() + "/"), string_array(q->options),
                make_stream(r->worker, false), make_stream(r->worker, false), make_stream(r->worker, true));
            if (lean_io_result_is_error(result) || lean_unbox_uint32(lean_io_result_get_value(result)) != 0)
                failure = "Lean ended with an error";
            lean_dec_ref(result);
        } catch (lo_abandoned const &) {}
        {
            std::lock_guard<std::mutex> lock(r->mutex);
            // before the input ended, the end was Lean's own decision
            if (r->error.empty() && !r->input_ended) r->error = failure.empty() ? "Lean ended" : failure;
            r->input_ended = true;
        }
        lo_stopping = true;
        {
            std::lock_guard<std::mutex> lock(g_mutex);
            r->ending = true;
            g_changed.notify_all();
        }
        // The task manager goes last: what the worker leaves behind has tasks and promises, and
        // dropping a promise may start those that wait for it.
        wait_for_tasks();
        {
            std::lock_guard<std::mutex> lock(g_mutex);
            r->idle = true;
            g_changed.notify_all();
        }
        lean_offline_restore_refs();
        lean_offline_reset_interpreter();
        wait_for_tasks();
        lean_finalize_task_manager();
    });
    while (lo_threads > 0) std::this_thread::sleep_for(std::chrono::milliseconds(1));
    lo_stopping = lo_abandon = false;
#ifdef __APPLE__
    malloc_zone_pressure_relief(nullptr, 0);
#else
    malloc_trim(0);
#endif
    std::lock_guard<std::mutex> lock(g_mutex);
    r->finished = true;
    g_changed.notify_all();
}

// Ends the worker: first by the end of its input, which Lean answers by returning. If something
// still runs after a while (an endless loop), its threads are made to leave.
void finish(std::shared_ptr<running> const & r, std::thread & thread) {
    end_input(*r);
    {
        std::unique_lock<std::mutex> lock(g_mutex);
        auto idle = [&] { return r->idle; };
        auto start = steady::now();
        while (!g_changed.wait_for(lock, std::chrono::milliseconds(50), idle)) {
            if (lo_abandon) {
                lean_offline_wake_tasks();
            } else if (steady::now() - start > seconds(4)) {
                log("Lean is still busy: giving up its threads");
                lo_abandon = true;
            }
        }
        g_changed.wait(lock, [&] { return r->finished; });
        g_running = nullptr;
    }
    thread.join();
    log_memory("worker " + std::to_string(r->worker) + " ended");
}

void start(std::shared_ptr<request> const & q, std::shared_ptr<running> & r, std::thread & thread) {
    if (!bundles_installed(q->bundles)) {
        std::mutex mutex;
        uint64_t done = 0, told = 0;
        auto time = steady::now();
        g_callbacks.progress(g_callbacks.context, q->worker, 0, q->unpacked);
        install_bundles(q->bundles, q->cancel, [&](uint64_t bytes) {
            std::lock_guard<std::mutex> lock(mutex);
            done += bytes;
            if (done - told < 8 << 20) return;
            told = done;
            g_callbacks.progress(g_callbacks.context, q->worker, std::min(done, q->unpacked), q->unpacked);
        });
        log("libraries unpacked in " + std::to_string(std::chrono::duration<double>(steady::now() - time).count()) + " s");
    } else {
        install_bundles(q->bundles, q->cancel, [](uint64_t) {});
    }
    if (q->cancel) throw cancelled();
    initialize_lean();
    if (q->cancel) throw cancelled();
    std::string directory = content_root() + "/" + q->directory;
    if (::chdir(directory.c_str()) != 0 && ::chdir(content_root().c_str()) != 0) throw error(directory);
    ::setenv("LEAN_SRC_PATH", directory.c_str(), 1);
    r = std::make_shared<running>(q->worker);
    {
        std::lock_guard<std::mutex> lock(g_mutex);
        g_running = r;
    }
    thread = std::thread(run_worker, q, r);
    g_callbacks.ready(g_callbacks.context, q->worker);
}

// The engine's thread: starts and ends the workers, one after another
void control() {
    while (true) {
        std::shared_ptr<request> q;
        std::vector<std::vector<std::string>> keep;
        {
            std::unique_lock<std::mutex> lock(g_mutex);
            g_changed.wait(lock, [] { return g_next || !g_keep.empty(); });
            q = std::move(g_next);
            g_next = nullptr;
            g_starting = q;
            keep.swap(g_keep);
        }
        try { for (auto const & bundles : keep) remove_other_bundles(bundles); }
        catch (std::exception const & e) { log(e.what()); }
        if (!q) continue;
        std::string problem;
        std::shared_ptr<running> r;
        std::thread thread;
        try {
            if (q->cancel) throw cancelled();
            start(q, r, thread);
            {
                std::unique_lock<std::mutex> lock(g_mutex);
                // also when Lean ends by itself: `finish` wakes the tasks that still wait for something
                g_changed.wait(lock, [&] { return r->ending || q->cancel; });
            }
        } catch (cancelled const &) {
        } catch (std::exception const & e) {
            problem = e.what();
        }
        if (r) {
            finish(r, thread);
            if (!q->cancel) problem = r->error.empty() ? "Lean ended" : r->error;
        }
        {
            std::lock_guard<std::mutex> lock(g_mutex);
            g_starting = nullptr;
        }
        g_callbacks.ended(g_callbacks.context, q->worker, problem.empty() || q->cancel ? nullptr : problem.c_str());
    }
}

std::vector<std::string> strings(char const * const * list) {
    std::vector<std::string> result;
    for (; list && *list; list++) result.push_back(*list);
    return result;
}

// "FILE SHA256 UNPACKED_BYTES": without the size, which is added to `unpacked`
std::vector<std::string> bundle_names(char const * const * list, uint64_t & unpacked) {
    std::vector<std::string> result = strings(list);
    for (std::string & s : result) {
        size_t space = s.rfind(' ');
        if (space == std::string::npos) continue;
        unpacked += std::strtoull(s.c_str() + space + 1, nullptr, 10);
        s.resize(space);
    }
    return result;
}

}
}

using namespace lo;

extern "C" char const * lo_init(char const * bundles, char const * data, lo_callbacks callbacks) {
    static std::string problem;
    g_callbacks = callbacks;
    try { images_init(bundles, data); }
    catch (std::exception const & e) { problem = e.what(); return problem.c_str(); }
    std::thread(control).detach();
    return nullptr;
}

extern "C" void lo_start(int worker, char const * const * bundles, char const * const * lean_path,
                         char const * const * options, char const * directory) {
    auto q = std::make_shared<request>();
    q->worker = worker;
    q->bundles = bundle_names(bundles, q->unpacked);
    q->lean_path = strings(lean_path);
    q->options = strings(options);
    q->directory = directory;
    std::shared_ptr<request> dropped;
    {
        std::lock_guard<std::mutex> lock(g_mutex);
        if (g_starting) g_starting->cancel = true;
        dropped = std::move(g_next);
        g_next = q;
        g_changed.notify_all();
    }
    if (dropped) g_callbacks.ended(g_callbacks.context, dropped->worker, nullptr);
}

extern "C" void lo_send(int worker, char const * json, size_t size) {
    std::shared_ptr<running> r;
    {
        std::lock_guard<std::mutex> lock(g_mutex);
        if (!g_running || g_running->worker != worker) return;
        r = g_running;
    }
    std::lock_guard<std::mutex> lock(r->mutex);
    if (r->input_ended) return;
    r->input += "Content-Length: " + std::to_string(size) + "\r\n\r\n";
    r->input.append(json, size);
    r->changed.notify_all();
}

extern "C" void lo_stop(int worker) {
    std::shared_ptr<request> dropped;
    {
        std::lock_guard<std::mutex> lock(g_mutex);
        if (g_starting && g_starting->worker == worker) g_starting->cancel = true;
        if (g_next && g_next->worker == worker) dropped = std::move(g_next), g_next = nullptr;
        g_changed.notify_all();
    }
    if (dropped) g_callbacks.ended(g_callbacks.context, worker, nullptr);
}

extern "C" void lo_keep_only(char const * const * bundles) {
    uint64_t unpacked = 0;
    std::lock_guard<std::mutex> lock(g_mutex);
    g_keep.push_back(bundle_names(bundles, unpacked));
    g_changed.notify_all();
}

// Lean's IO.Process.exit and forceExit, e.g. as the document's imports changed: only the worker
// ends. This thread leaves at once, the others when `finish` gives them up.
extern "C" void lo_lean_exit(int code) {
    std::shared_ptr<running> r;
    {
        std::lock_guard<std::mutex> lock(g_mutex);
        r = g_running;
    }
    if (!r) return;
    {
        std::lock_guard<std::mutex> lock(r->mutex);
        if (r->error.empty() && !r->input_ended) r->error = "Lean ended (code " + std::to_string(code) + ")";
    }
    lo_abandon = true;
    end_input(*r);
    throw lo_abandoned();
}
