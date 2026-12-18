// Tests the real C++/JavaScript transport and pthread bootstrap, without Lean.
#include <cstdio>
#include <cstdint>
#include <cstddef>
#include <climits>
#include <atomic>
#include <mutex>
#include <thread>
#include <algorithm>
#include <cstring>
#include <emscripten.h>
#include <emscripten/threading.h>
#include "../../engine/web-stdio.h"
int main() {
    FILE * out = std::fopen("/tmp/transport.txt", "wb");
    std::fputs("ok", out); std::fclose(out);
    std::thread([] {
        FILE * in = std::fopen("/tmp/transport.txt", "rb");
        char check[2];
        if (!in || std::fread(check, 1, 2, in) != 2 || std::memcmp(check, "ok", 2)) std::abort();
        std::fclose(in);
        unsigned char bytes[256];
        auto count = web_read(bytes, sizeof(bytes));
        web_write(stdout, bytes, count);
    }).join();
}
