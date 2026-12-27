// The app's engine: Lean's file worker in the app's own process. One worker runs at a time.
// All functions return at once and may be called on any thread; the callbacks come on other ones.
#pragma once
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct lo_callbacks {
    void * context;
    // the worker takes messages from now on
    void (*ready)(void * context, int worker);
    // a message (JSON) of Lean's language server protocol
    void (*message)(void * context, int worker, char const * json, size_t size);
    // the worker ended or did not start; `error` is NULL after lo_stop or a newer lo_start
    void (*ended)(void * context, int worker, char const * error);
    // libraries are unpacked for the worker, once after installing the app
    void (*progress)(void * context, int worker, uint64_t done, uint64_t total);
    void (*log)(void * context, char const * line);
} lo_callbacks;

// `bundles`: the folder with the packed libraries. `data`: a folder of the app, for unpacked ones.
// Returns NULL or what went wrong.
char const * lo_init(char const * bundles, char const * data, lo_callbacks callbacks);

// Starts a worker, whose number the caller chooses; the one before it ends. Lists end with NULL.
// `bundles`: "FILE SHA256 UNPACKED_BYTES" of each bundle that the libraries need. `lean_path`:
// the libraries' folders in the content folder. `options`: NAME=VALUE. `directory`: the game's.
void lo_start(int worker, char const * const * bundles, char const * const * lean_path,
              char const * const * options, char const * directory);
// Sends a message (JSON) to the worker, if it still runs
void lo_send(int worker, char const * json, size_t size);
void lo_stop(int worker);
// Deletes the unpacked libraries of an earlier version of the app; `bundles` as for lo_start
void lo_keep_only(char const * const * bundles);

#ifdef __cplusplus
}
#endif
