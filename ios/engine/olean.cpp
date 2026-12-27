// Moves Lean's compacted files (.olean, .ir) to another address: the walk over the objects of
// lean::region_reader (runtime/compact.cpp), for several files that refer to each other.
#include <cstring>
#include <map>
#include <lean/lean.h>
#include "images.h"

namespace lo {
namespace {

constexpr uint64_t HEADER = 88;     // olean_header of library/module.cpp; the root pointer follows
constexpr uint64_t BASE_FIELD = 80;

bool ends_with(std::string const & s, char const * end) {
    size_t n = std::strlen(end);
    return s.size() >= n && s.compare(s.size() - n, n, end) == 0;
}

struct part {
    image_file const * file;
    char * data;
    uint64_t old_base, new_base, size;
};

[[noreturn]] void broken(part const & p, char const * what) {
    throw error(p.file->path + ": " + what);
}

// content/olean_filter.py: a pointer into the file itself is stored as the distance back to its
// target. The function is its own inverse.
void unfilter(part const & p) {
    if (p.old_base + p.size >= uint64_t(1) << 63) return;
    uint64_t base = p.old_base, size = p.size;
    for (uint64_t pos = HEADER; pos + 8 <= size; pos += 8) {
        uint64_t * word = reinterpret_cast<uint64_t *>(p.data + pos);
        uint64_t target = *word - base;
        if (target >= size) continue;
        uint64_t distance = pos + size - target;
        *word = base + (distance >= size ? distance - size : distance);
    }
}

class mover {
    part const & self;
    std::vector<part> const & parts;  // the module's files, which may refer to earlier ones

    lean_object * moved(lean_object * o) const {
        if (lean_is_scalar(o)) return o;
        uint64_t address = reinterpret_cast<uint64_t>(o);
        if (address - self.old_base < self.size)
            return reinterpret_cast<lean_object *>(self.new_base + (address - self.old_base));
        for (part const & p : parts)
            if (address - p.old_base < p.size)
                return reinterpret_cast<lean_object *>(p.new_base + (address - p.old_base));
        broken(self, "a pointer outside of the module's files");
    }
    void move(lean_object ** it, size_t n) const {
        for (lean_object ** end = it + n; it != end; ++it) *it = moved(*it);
    }

public:
    mover(part const & self, std::vector<part> const & parts):self(self), parts(parts) {}

    void run() const {
        uint64_t pos = HEADER, size = self.size;
        move(reinterpret_cast<lean_object **>(self.data + pos), 1);
        pos += sizeof(lean_object *);
        while (pos < size) {
            if (size - pos < sizeof(lean_object)) broken(self, "it ends within an object");
            lean_object * o = reinterpret_cast<lean_object *>(self.data + pos);
            uint8_t tag = lean_ptr_tag(o);
            uint64_t length;
            // the size is checked before the fields are touched
            auto check = [&](uint64_t n) {
                if (n < sizeof(lean_object) || n > size - pos) broken(self, "an object of a wrong size");
                length = n;
            };
            if (tag <= LeanMaxCtorTag) {
                check(o->m_cs_sz);
                if (sizeof(lean_object) + uint64_t(lean_ptr_other(o)) * 8 > length) broken(self, "a wrong constructor");
                move(lean_to_ctor(o)->m_objs, lean_ptr_other(o));
            } else {
                switch (tag) {
                case LeanArray:
                    check(sizeof(lean_array_object));
                    if (lean_to_array(o)->m_size > (size - pos) / 8) broken(self, "a wrong array");
                    check(sizeof(lean_array_object) + lean_to_array(o)->m_size * 8);
                    move(lean_to_array(o)->m_data, lean_to_array(o)->m_size);
                    break;
                case LeanScalarArray:
                    check(sizeof(lean_sarray_object));
                    if (lean_to_sarray(o)->m_size > size - pos) broken(self, "a wrong array");
                    check(sizeof(lean_sarray_object) + lean_to_sarray(o)->m_size * lean_ptr_other(o));
                    break;
                case LeanString:
                    check(sizeof(lean_string_object));
                    if (lean_to_string(o)->m_size > size - pos) broken(self, "a wrong string");
                    check(sizeof(lean_string_object) + lean_to_string(o)->m_size);
                    break;
                case LeanMPZ: {
                    // object header, then GMP's __mpz_struct: two ints and the digits' address
                    check(sizeof(lean_object) + 16);
                    int32_t digits = reinterpret_cast<int32_t *>(self.data + pos + sizeof(lean_object))[1];
                    check(sizeof(lean_object) + 16 + 8 * uint64_t(digits < 0 ? -int64_t(digits) : digits));
                    lean_object ** address = reinterpret_cast<lean_object **>(self.data + pos + sizeof(lean_object) + 8);
                    uint64_t old = reinterpret_cast<uint64_t>(*address);
                    if (old - self.old_base >= size) broken(self, "a wrong number");
                    *address = reinterpret_cast<lean_object *>(self.new_base + (old - self.old_base));
                    break;
                }
                case LeanThunk:
                    check(sizeof(lean_thunk_object));
                    move(reinterpret_cast<lean_object **>(&lean_to_thunk(o)->m_value), 1);
                    break;
                case LeanRef:
                    check(sizeof(lean_ref_object));
                    move(&lean_to_ref(o)->m_value, 1);
                    break;
                case LeanTask:
                    check(sizeof(lean_task_object));
                    move(reinterpret_cast<lean_object **>(&lean_to_task(o)->m_value), 1);
                    break;
                default:
                    broken(self, "an object that cannot be moved");
                }
            }
            pos += (length + 7) & ~uint64_t(7);
        }
    }
};

}

void rebase_image(char * data, std::vector<image_file> const & files, uint64_t base, bool filtered) {
    // the files of a module that may refer to each other: NAME.olean, NAME.olean.server,
    // NAME.olean.private; and NAME.ir.sig, NAME.ir
    std::map<std::string, std::vector<part>> groups;
    for (image_file const & f : files) {
        part p { &f, data + f.offset, 0, base + f.offset, f.size };
        if (f.size < HEADER + 8 || std::memcmp(p.data, "olean", 5) != 0 || p.data[5] != 2)
            broken(p, "not a compiled Lean file of the known format");
        std::memcpy(&p.old_base, p.data + BASE_FIELD, 8);
        std::string group = f.path;
        if (size_t i = group.rfind(".olean"); i != std::string::npos) group.resize(i + 6);
        else if (ends_with(group, ".ir.sig")) group.resize(group.size() - 4);
        if (filtered && f.path.find(".olean") != std::string::npos) unfilter(p);
        groups[group].push_back(p);
    }
    for (auto const & [name, parts] : groups) {
        for (part const & p : parts) {
            if (p.old_base != p.new_base || filtered) mover(p, parts).run();
            std::memcpy(p.data + BASE_FIELD, &p.new_base, 8);
        }
    }
}

}
