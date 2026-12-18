// Browser LSP transport. No JavaScript proxy is called while Lean waits for stdin.
// Included inside namespace lean by patch-lean-web.py.
static constexpr uint32_t web_capacity = 1024 * 1024;
struct WebRing {
    std::atomic<uint32_t> read{0}, write{0}, sequence{0}, closed{0};
    unsigned char bytes[web_capacity];
};
static_assert(offsetof(WebRing, bytes) == 16);
static WebRing web_rings[3];
static std::mutex web_output_mutex[2];
extern "C" EMSCRIPTEN_KEEPALIVE uintptr_t lean_web_ring(int n) {
    return reinterpret_cast<uintptr_t>(&web_rings[n]);
}
static size_t web_read(unsigned char * dst, size_t size) {
    auto & q = web_rings[0];
    while (size) {
        auto sequence = q.sequence.load();
        auto read = q.read.load();
        auto count = q.write.load() - read;
        if (count) {
            count = std::min<size_t>(count, size);
            for (uint32_t i = 0; i < count; ++i) dst[i] = q.bytes[(read + i) % web_capacity];
            q.read.store(read + count);
            q.sequence.fetch_add(1);
            emscripten_futex_wake(&q.sequence, INT_MAX);
            return count;
        }
        if (q.closed.load()) return 0;
        emscripten_futex_wait(&q.sequence, sequence, 1000);
    }
    return 0;
}
static size_t web_write(FILE * fp, unsigned char const * src, size_t size) {
    unsigned n = fp == stdout ? 1 : 2;
    std::lock_guard<std::mutex> lock(web_output_mutex[n - 1]);
    auto & q = web_rings[n];
    size_t done = 0;
    while (done < size) {
        auto sequence = q.sequence.load();
        auto write = q.write.load();
        auto space = web_capacity - (write - q.read.load());
        if (!space) { emscripten_futex_wait(&q.sequence, sequence, 1000); continue; }
        auto count = std::min<size_t>(space, size - done);
        for (size_t i = 0; i < count; ++i) q.bytes[(write + i) % web_capacity] = src[done + i];
        q.write.store(write + count);
        done += count;
    }
    return size;
}
