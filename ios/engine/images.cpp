// Installs, places and maps the library images; see images.h.
#include <algorithm>
#include <cerrno>
#include <cstring>
#include <dirent.h>
#include <fcntl.h>
#include <fstream>
#include <map>
#include <mutex>
#include <shared_mutex>
#include <sstream>
#include <sys/mman.h>
#include <sys/stat.h>
#include <thread>
#include <unistd.h>
#include <unordered_map>
#include <unordered_set>
#ifdef __APPLE__
#include <mach/mach.h>
#endif
#include "hooks.h"
#include "images.h"

namespace lo {
namespace {

std::string g_bundles, g_images, g_root;
std::mutex g_mutex;                      // g_known and the choice of addresses
std::map<std::string, image> g_known;    // installed, by key

// what Lean may look up: the files of the mapped images and the folders that contain them
struct mapped_file { char const * data; size_t size; };
std::shared_mutex g_files_mutex;
std::unordered_map<std::string, mapped_file> g_files;
std::unordered_set<std::string> g_folders;
std::vector<std::pair<uint64_t, uint64_t>> g_ranges;

[[noreturn]] void fail(std::string const & what) { throw error(what + ": " + std::strerror(errno)); }

uint64_t page_size() {
    static uint64_t const size = static_cast<uint64_t>(::sysconf(_SC_PAGESIZE));
    return size;
}
uint64_t pages(uint64_t size) { return (size + page_size() - 1) & ~(page_size() - 1); }

// Addresses are taken from the top of what the process may have, where iOS puts the least.
uint64_t address_limit() {
#ifdef __APPLE__
    task_vm_info_data_t info;
    mach_msg_type_number_t count = TASK_VM_INFO_COUNT;
    if (task_info(mach_task_self(), TASK_VM_INFO, reinterpret_cast<task_info_t>(&info), &count) == KERN_SUCCESS
        && count >= TASK_VM_INFO_REV1_COUNT && info.max_address > uint64_t(1) << 32)
        return info.max_address;
#endif
    return 0x458000000;  // an iPhone with more than 3 GB of memory
}

// Reserves `size` bytes of addresses that no other known image has, if possible.
// Called with g_mutex held.
char * reserve(uint64_t size, std::string const & key) {
    std::vector<std::pair<uint64_t, uint64_t>> taken;
    for (auto const & [k, i] : g_known)
        if (i.base && k != key) taken.push_back({ i.base, i.base + pages(i.size) });
    std::sort(taken.rbegin(), taken.rend());
    std::vector<uint64_t> hints;
    uint64_t top = address_limit() & ~(page_size() - 1);
    for (auto const & [start, end] : taken) {
        if (end <= top && top - end >= size) hints.push_back(top - size);
        top = std::min(top, start);
    }
    // below all of them, further and further down
    for (uint64_t step = 0; top >= size + step + (uint64_t(1) << 32) && hints.size() < 200; step += 32 << 20)
        hints.push_back(top - size - step);
    hints.push_back(0);
    for (uint64_t hint : hints) {
        void * p = ::mmap(reinterpret_cast<void *>(hint), size, PROT_NONE, MAP_PRIVATE | MAP_ANON, -1, 0);
        if (p == MAP_FAILED) continue;
        // without MAP_FIXED the system may choose another address than the wanted one
        if (hint == 0 || reinterpret_cast<uint64_t>(p) == hint) return static_cast<char *>(p);
        ::munmap(p, size);
    }
    throw error("this device has no room for the libraries among the app's addresses");
}

std::string image_path(std::string const & key) { return g_images + "/" + key + ".img"; }
std::string index_path(std::string const & key) { return g_images + "/" + key + ".idx"; }

void write_index(image const & i) {
    std::string path = index_path(i.key), temporary = path + ".new";
    std::ofstream out(temporary, std::ios::trunc);
    out << "lean-offline-image 1\n" << i.base << " " << i.size << "\n";
    for (image_file const & f : i.files) out << f.offset << " " << f.size << " " << f.path << "\n";
    out << "end\n";
    out.close();
    if (!out || ::rename(temporary.c_str(), path.c_str()) != 0) fail(path);
}

bool read_index(std::string const & key, image & i) {
    std::ifstream in(index_path(key));
    std::string line;
    if (!std::getline(in, line) || line != "lean-offline-image 1" || !std::getline(in, line)) return false;
    i.key = key;
    if (!(std::istringstream(line) >> i.base >> i.size) || i.base == 0) return false;
    while (std::getline(in, line)) {
        if (line == "end") {
            struct stat st;
            return ::stat(image_path(key).c_str(), &st) == 0 && static_cast<uint64_t>(st.st_size) == i.size;
        }
        image_file f;
        size_t a = line.find(' '), b = a == std::string::npos ? a : line.find(' ', a + 1);
        if (b == std::string::npos) return false;
        f.offset = std::stoull(line); f.size = std::stoull(line.substr(a + 1)); f.path = line.substr(b + 1);
        if (f.offset > i.size || f.size > i.size - f.offset) return false;
        i.files.push_back(f);
    }
    return false;
}

struct open_file {
    int fd;
    open_file(std::string const & path, int flags):fd(::open(path.c_str(), flags | O_CLOEXEC)) { if (fd < 0) fail(path); }
    ~open_file() { ::close(fd); }
};

// Corrects the pointers in the image's file for the address `base`
void rebase_file(image const & i, uint64_t base, bool filtered) {
    if (i.size == 0) return;
    open_file file(image_path(i.key), O_RDWR);
    void * p = ::mmap(nullptr, i.size, PROT_READ | PROT_WRITE, MAP_SHARED, file.fd, 0);
    if (p == MAP_FAILED) fail(image_path(i.key));
    struct unmap { void * p; size_t n; ~unmap() { ::munmap(p, n); } } guard { p, i.size };
    rebase_image(static_cast<char *>(p), i.files, base, filtered);
}

void publish(image const & i) {
    std::unique_lock<std::shared_mutex> lock(g_files_mutex);
    for (image_file const & f : i.files) {
        std::string path = g_root + "/" + f.path;
        g_files[path] = { reinterpret_cast<char const *>(i.base + f.offset), f.size };
        for (size_t end = path.rfind('/'); end != std::string::npos && end > g_root.size(); end = path.rfind('/', end - 1))
            if (!g_folders.insert(path.substr(0, end)).second) break;
    }
    if (i.size) g_ranges.push_back({ i.base, i.base + i.size });
}

// Maps the image, at a new address if its own is in use. Called with g_mutex held.
void map_image(image & i) {
    if (i.mapped) return;
    if (i.size) {
        open_file file(image_path(i.key), O_RDONLY);
        void * wanted = reinterpret_cast<void *>(i.base);
#ifdef MAP_FIXED_NOREPLACE
        void * p = ::mmap(wanted, i.size, PROT_READ, MAP_PRIVATE | MAP_FIXED_NOREPLACE, file.fd, 0);
#else
        void * p = ::mmap(wanted, i.size, PROT_READ, MAP_PRIVATE, file.fd, 0);
#endif
        if (p != wanted) {
            if (p != MAP_FAILED) ::munmap(p, i.size);
            char * place = reserve(pages(i.size), i.key);
            // an index without an address means "unpack again", should the app end in between
            image changed = i;
            changed.base = 0;
            write_index(changed);
            i.base = 0;
            rebase_file(i, reinterpret_cast<uint64_t>(place), false);
            i.base = reinterpret_cast<uint64_t>(place);
            write_index(i);
            if (::mmap(place, i.size, PROT_READ, MAP_PRIVATE | MAP_FIXED, file.fd, 0) != place) fail(i.key);
        }
    }
    i.mapped = true;
    publish(i);
}

// "FILE SHA256" of a bundle: its file name, and a short name for its image
struct bundle_name {
    std::string file, key;
    explicit bundle_name(std::string const & s) {
        size_t space = s.find(' ');
        file = s.substr(0, space);
        if (space == std::string::npos || file.empty() || file.find('/') != std::string::npos || s.size() < space + 17
            || s.find_first_not_of("0123456789abcdef", space + 1) != std::string::npos)
            throw error("not a bundle: " + s);
        key = s.substr(space + 1, 32);
    }
};

void install(bundle_name const & name, std::atomic<bool> const & cancel, std::function<void(uint64_t)> const & progress) {
    image i;
    i.key = name.key;
    std::string temporary = image_path(name.key);
    ::unlink(index_path(name.key).c_str());
    i.files = unpack_bundle(g_bundles + "/" + name.file, temporary, g_root, cancel, progress);
    struct stat st;
    if (::stat(temporary.c_str(), &st) != 0) fail(temporary);
    i.size = static_cast<uint64_t>(st.st_size);
    char * place = nullptr;
    if (i.size) {
        std::lock_guard<std::mutex> lock(g_mutex);
        place = reserve(pages(i.size), i.key);
        image planned = i;
        planned.base = reinterpret_cast<uint64_t>(place);
        planned.files.clear();
        g_known[i.key] = planned;  // so that no other image is put there
    }
    try {
        i.base = i.size ? reinterpret_cast<uint64_t>(place) : page_size();
        rebase_file(i, i.base, true);
        write_index(i);
        if (i.size) {
            open_file file(temporary, O_RDONLY);
            if (::mmap(place, i.size, PROT_READ, MAP_PRIVATE | MAP_FIXED, file.fd, 0) != place) fail(temporary);
        }
    } catch (...) {
        if (place) ::munmap(place, pages(i.size));
        std::lock_guard<std::mutex> lock(g_mutex);
        g_known.erase(i.key);
        throw;
    }
    std::lock_guard<std::mutex> lock(g_mutex);
    i.mapped = true;
    publish(i);
    g_known[i.key] = std::move(i);
}

}

void images_init(std::string const & bundles, std::string const & data) {
    g_bundles = bundles;
    g_images = data + "/images";
    g_root = data + "/content";
    for (std::string const & dir : { data, g_images, g_root })
        if (::mkdir(dir.c_str(), 0755) != 0 && errno != EEXIST) fail(dir);
    if (DIR * dir = ::opendir(g_images.c_str())) {
        while (dirent * entry = ::readdir(dir)) {
            std::string name = entry->d_name;
            if (name.size() < 5 || name.substr(name.size() - 4) != ".idx") continue;
            image i;
            std::string key = name.substr(0, name.size() - 4);
            if (read_index(key, i)) g_known[key] = std::move(i);
        }
        ::closedir(dir);
    }
}

std::string const & content_root() { return g_root; }

bool bundles_installed(std::vector<std::string> const & bundles) {
    std::lock_guard<std::mutex> lock(g_mutex);
    return std::all_of(bundles.begin(), bundles.end(), [](std::string const & b) { return g_known.count(bundle_name(b).key); });
}

void install_bundles(std::vector<std::string> const & bundles, std::atomic<bool> const & cancel,
                     std::function<void(uint64_t)> const & progress) {
    std::vector<bundle_name> missing;
    {
        std::lock_guard<std::mutex> lock(g_mutex);
        for (std::string const & b : bundles) {
            bundle_name name(b);
            auto known = g_known.find(name.key);
            if (known == g_known.end()) missing.push_back(name);
            else map_image(known->second);
        }
    }
    // each decompression needs up to 32 MB for its dictionary
    std::atomic<size_t> next { 0 };
    std::mutex mutex;
    std::exception_ptr problem;
    std::atomic<bool> stop { false };
    std::vector<std::thread> threads;
    auto work = [&] {
        for (size_t n; !stop && (n = next++) < missing.size();) {
            try { install(missing[n], cancel, progress); }
            catch (...) {
                std::lock_guard<std::mutex> lock(mutex);
                if (!problem) problem = std::current_exception();
                stop = true;
            }
        }
    };
    size_t count = std::min<size_t>({ missing.size(), 3, std::max(1u, std::thread::hardware_concurrency()) });
    for (size_t i = 0; i < count; i++) threads.emplace_back(work);
    for (std::thread & t : threads) t.join();
    if (problem) std::rethrow_exception(problem);
}

void remove_other_bundles(std::vector<std::string> const & keep) {
    std::unordered_set<std::string> keys;
    for (std::string const & b : keep) keys.insert(bundle_name(b).key);
    std::lock_guard<std::mutex> lock(g_mutex);
    std::vector<std::string> old;
    if (DIR * dir = ::opendir(g_images.c_str())) {
        while (dirent * entry = ::readdir(dir)) {
            std::string name = entry->d_name;
            std::string key = name.substr(0, name.find('.'));
            auto known = g_known.find(key);
            if (key.empty() || keys.count(key) || (known != g_known.end() && known->second.mapped)) continue;
            old.push_back(name);
            if (known != g_known.end()) g_known.erase(known);
        }
        ::closedir(dir);
    }
    for (std::string const & name : old) ::unlink((g_images + "/" + name).c_str());
}

}

extern "C" {

bool lo_image_find(char const * path, char const ** data, size_t * size) {
    std::shared_lock<std::shared_mutex> lock(lo::g_files_mutex);
    auto found = lo::g_files.find(path);
    if (found == lo::g_files.end()) return false;
    *data = found->second.data;
    *size = found->second.size;
    return true;
}

lo_image_kind lo_image_stat(char const * path, uint64_t * size) {
    std::shared_lock<std::shared_mutex> lock(lo::g_files_mutex);
    auto found = lo::g_files.find(path);
    if (found != lo::g_files.end()) { *size = found->second.size; return LO_IMAGE_FILE; }
    return lo::g_folders.count(path) ? LO_IMAGE_DIRECTORY : LO_IMAGE_NONE;
}

bool lo_image_contains(void const * address) {
    uint64_t a = reinterpret_cast<uint64_t>(address);
    std::shared_lock<std::shared_mutex> lock(lo::g_files_mutex);
    return std::any_of(lo::g_ranges.begin(), lo::g_ranges.end(), [&](auto const & r) { return a >= r.first && a < r.second; });
}

}
