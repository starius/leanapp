// What the patched parts of Lean's runtime (patch-lean.py) and the app's engine tell each other.
#pragma once
#include <atomic>
#include <cstddef>
#include <cstdint>

// Thrown through Lean's threads when a worker that does not stop is given up: iOS has no process
// that could be ended instead. Not an std::exception, so that nothing on the way takes it for an
// error of Lean.
struct __attribute__((visibility("default"))) lo_abandoned {};

extern "C" {
// images.cpp: the libraries' files, which are parts of a few large mapped files
bool lo_image_find(char const * path, char const ** data, size_t * size);
enum lo_image_kind { LO_IMAGE_NONE = 0, LO_IMAGE_FILE = 1, LO_IMAGE_DIRECTORY = 2 };
lo_image_kind lo_image_stat(char const * path, uint64_t * size);
bool lo_image_contains(void const * address);

// worker.cpp: Lean wants to end its process (IO.Process.exit). Does not return in a worker.
void lo_lean_exit(int code);

// the patched runtime: what a new worker needs to start from the state of a new process
void lean_offline_save_refs();     // after Lean's initialization: remembers every global IO.Ref
void lean_offline_restore_refs();  // gives them their values back
void lean_offline_reset_interpreter();
void lean_offline_wake_tasks();    // threads that wait for a task look at lo_abandon
bool lean_offline_tasks_idle();    // whether no task runs or waits for its turn
}

extern std::atomic<int> lo_threads;     // Lean's threads
extern std::atomic<bool> lo_stopping;   // set while a worker ends: IO.checkCanceled is true
// set while a worker is given up: the runtime's checkpoints throw lo_abandoned
extern std::atomic<bool> lo_abandon;
inline void lo_check_abandoned() {
    if (__builtin_expect(lo_abandon.load(std::memory_order_relaxed), 0)) throw lo_abandoned();
}
