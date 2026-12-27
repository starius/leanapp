// Unpacks a bundle of the app (content/make_bundles.py): a tar file compressed with xz.
#include <cerrno>
#include <climits>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fcntl.h>
#include <memory>
#include <sys/stat.h>
#include <unistd.h>
#include "images.h"
extern "C" {
#include "xz.h"
}

namespace lo {
namespace {

[[noreturn]] void fail(std::string const & what) {
    throw error(what + ": " + std::strerror(errno));
}

struct fd {
    int value;
    explicit fd(int value):value(value) {}
    ~fd() { if (value >= 0) ::close(value); }
    fd(fd const &) = delete;
};

void write_all(int file, char const * data, size_t size, std::string const & path) {
    while (size > 0) {
        ssize_t n = ::write(file, data, size);
        if (n < 0) { if (errno == EINTR) continue; fail(path); }
        data += n; size -= static_cast<size_t>(n);
    }
}

void make_parents(std::string const & path) {
    for (size_t i = path.find('/', 1); i != std::string::npos; i = path.find('/', i + 1)) {
        std::string dir = path.substr(0, i);
        if (::mkdir(dir.c_str(), 0755) != 0 && errno != EEXIST) fail(dir);
    }
}

// the uncompressed bytes of an xz file
class xz_reader {
    fd m_file;
    std::string m_path;
    std::unique_ptr<xz_dec, void (*)(xz_dec *)> m_decoder;
    std::vector<uint8_t> m_in, m_out;
    xz_buf m_buffer = {};
    size_t m_read = 0;  // of m_out
    bool m_end = false;

    void fill() {
        m_read = 0;
        m_buffer.out_pos = 0;
        while (m_buffer.out_pos == 0 && !m_end) {
            if (m_buffer.in_pos == m_buffer.in_size) {
                ssize_t n;
                do n = ::read(m_file.value, m_in.data(), m_in.size()); while (n < 0 && errno == EINTR);
                if (n < 0) fail(m_path);
                m_buffer.in_pos = 0;
                m_buffer.in_size = static_cast<size_t>(n);
            }
            xz_ret r = xz_dec_run(m_decoder.get(), &m_buffer);
            if (r == XZ_STREAM_END) m_end = true;
            else if (r != XZ_OK) throw error(m_path + ": damaged (" + std::to_string(r) + ")");
        }
    }

public:
    explicit xz_reader(std::string const & path):
        m_file(::open(path.c_str(), O_RDONLY | O_CLOEXEC)), m_path(path),
        m_decoder(xz_dec_init(XZ_DYNALLOC, 64u << 20), xz_dec_end), m_in(1 << 16), m_out(1 << 18) {
        static bool const tables = (xz_crc32_init(), true);
        (void)tables;
        if (m_file.value < 0) fail(path);
        if (!m_decoder) throw error("not enough memory");
        m_buffer.in = m_in.data();
        m_buffer.out = m_out.data();
        m_buffer.out_size = m_out.size();
    }

    // up to `size` of the next bytes; none at the end
    std::pair<char const *, size_t> next(size_t size) {
        if (m_read == m_buffer.out_pos) fill();
        size_t n = std::min(size, m_buffer.out_pos - m_read);
        char const * data = reinterpret_cast<char const *>(m_out.data()) + m_read;
        m_read += n;
        return { data, n };
    }

    void read(char * target, size_t size) {
        while (size > 0) {
            auto [data, n] = next(size);
            if (n == 0) throw error(m_path + ": it ends too early");
            std::memcpy(target, data, n);
            target += n; size -= n;
        }
    }

    std::string const & path() const { return m_path; }
};

uint64_t octal(char const * field, size_t size) {
    uint64_t value = 0;
    for (size_t i = 0; i < size && field[i]; i++)
        if (field[i] >= '0' && field[i] <= '7') value = value * 8 + static_cast<uint64_t>(field[i] - '0');
    return value;
}

// "LENGTH KEY=VALUE\n" records of a pax header
void pax_records(std::string const & data, std::string & path, uint64_t & size, bool & has_size) {
    size_t pos = 0;
    while (pos < data.size()) {
        size_t space = data.find(' ', pos);
        if (space == std::string::npos) return;
        size_t length = std::strtoull(data.c_str() + pos, nullptr, 10);
        if (length < space - pos + 2 || pos + length > data.size()) return;
        std::string record = data.substr(space + 1, pos + length - space - 2);
        size_t equals = record.find('=');
        if (equals != std::string::npos) {
            if (record.compare(0, equals, "path") == 0) path = record.substr(equals + 1);
            if (record.compare(0, equals, "size") == 0) {
                size = std::strtoull(record.c_str() + equals + 1, nullptr, 10);
                has_size = true;
            }
        }
        pos += length;
    }
}

bool is_lean_file(std::string const & path) {
    for (char const * end : { ".olean", ".olean.server", ".olean.private", ".ir", ".ir.sig" }) {
        size_t n = std::strlen(end);
        if (path.size() > n && path.compare(path.size() - n, n, end) == 0) return true;
    }
    return false;
}

bool safe_path(std::string const & path) {
    if (path.empty() || path[0] == '/') return false;
    for (size_t pos = 0; pos <= path.size();) {
        size_t end = std::min(path.find('/', pos), path.size());
        std::string part = path.substr(pos, end - pos);
        if (part.empty() || part == "." || part == "..") return false;
        pos = end + 1;
    }
    return true;
}

}

std::vector<image_file> unpack_bundle(std::string const & bundle, std::string const & image_path,
                                      std::string const & root, std::atomic<bool> const & cancel,
                                      std::function<void(uint64_t)> const & progress) {
    xz_reader in(bundle);
    fd image(::open(image_path.c_str(), O_RDWR | O_CREAT | O_TRUNC | O_CLOEXEC, 0644));
    if (image.value < 0) fail(image_path);
    std::vector<image_file> files;
    uint64_t image_size = 0;
    std::string long_path;
    uint64_t long_size = 0;
    bool has_long_size = false;
    char header[512];
    while (true) {
        if (cancel) throw cancelled();
        in.read(header, sizeof(header));
        if (header[0] == 0) break;  // the end of the archive
        uint64_t size = octal(header + 124, 12);
        char type = header[156];
        if (type == 'x' || type == 'g') {
            if (size > 1 << 20) throw error(bundle + ": a wrong header");
            std::string data(size, '\0');
            in.read(data.data(), size);
            char padding[512];
            in.read(padding, (512 - size % 512) % 512);
            if (type == 'x') pax_records(data, long_path, long_size, has_long_size);
            continue;
        }
        std::string path = !long_path.empty() ? long_path : std::string(header, strnlen(header, 100));
        if (long_path.empty() && header[345]) path = std::string(header + 345, strnlen(header + 345, 155)) + "/" + path;
        if (has_long_size) size = long_size;
        long_path.clear(); has_long_size = false;
        if (type != '0' && type != 0) throw error(bundle + ": an entry that is not a file: " + path);
        if (!safe_path(path)) throw error(bundle + ": a wrong path: " + path);

        bool lean = is_lean_file(path);
        std::string target = root + "/" + path;
        int file = image.value;
        std::unique_ptr<fd> own;
        if (lean) {
            files.push_back({ path, image_size, size });
        } else {
            make_parents(target);
            own.reset(new fd(::open(target.c_str(), O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0644)));
            if ((file = own->value) < 0) fail(target);
        }
        for (uint64_t left = size; left > 0;) {
            if (cancel) throw cancelled();
            auto [data, n] = in.next(static_cast<size_t>(std::min<uint64_t>(left, SIZE_MAX)));
            if (n == 0) throw error(bundle + ": it ends too early");
            write_all(file, data, n, lean ? image_path : target);
            left -= n;
            progress(n);
        }
        char padding[512] = {};
        if (lean) {
            // objects are aligned to 8 bytes; 64 is a cache line
            uint64_t aligned = (image_size + size + 63) & ~uint64_t(63);
            write_all(file, padding, aligned - image_size - size, image_path);
            image_size = aligned;
        }
        in.read(padding, (512 - size % 512) % 512);
    }
    return files;
}

}
