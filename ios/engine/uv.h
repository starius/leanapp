/* The few parts of libuv that Lean's runtime/io.cpp uses, for the iOS engine, which has no libuv.
   Files that are part of a library image (images.cpp) are found by uv_fs_stat. */
#pragma once
#include <arpa/inet.h>
#include <cerrno>
#include <climits>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <string>
#include <netinet/in.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <unistd.h>
#include "hooks.h"

/* as in libuv 1.52: ENODATA and ENOEXEC have codes */
#define UV_VERSION_HEX 0x013400
enum {
#define LO_UV(NAME) UV_##NAME = -NAME,
    LO_UV(E2BIG) LO_UV(EACCES) LO_UV(EADDRINUSE) LO_UV(EADDRNOTAVAIL) LO_UV(EAFNOSUPPORT)
    LO_UV(EAGAIN) LO_UV(EBADF) LO_UV(EBUSY) LO_UV(ECONNABORTED) LO_UV(ECONNREFUSED)
    LO_UV(ECONNRESET) LO_UV(EDESTADDRREQ) LO_UV(EEXIST) LO_UV(EFAULT) LO_UV(EFBIG)
    LO_UV(EHOSTUNREACH) LO_UV(EILSEQ) LO_UV(EINTR) LO_UV(EINVAL) LO_UV(EIO) LO_UV(EISCONN)
    LO_UV(EISDIR) LO_UV(ELOOP) LO_UV(EMFILE) LO_UV(EMLINK) LO_UV(EMSGSIZE) LO_UV(ENAMETOOLONG)
    LO_UV(ENETDOWN) LO_UV(ENETUNREACH) LO_UV(ENFILE) LO_UV(ENOBUFS) LO_UV(ENODEV) LO_UV(ENOENT)
    LO_UV(ENOMEM) LO_UV(ENOPROTOOPT) LO_UV(ENOSPC) LO_UV(ENOSYS) LO_UV(ENOTCONN) LO_UV(ENOTDIR)
    LO_UV(ENOTEMPTY) LO_UV(ENOTSOCK) LO_UV(ENOTTY) LO_UV(ENXIO) LO_UV(EPERM) LO_UV(EPIPE)
    LO_UV(EPROTO) LO_UV(EPROTONOSUPPORT) LO_UV(EPROTOTYPE) LO_UV(ERANGE) LO_UV(EROFS)
    LO_UV(ESPIPE) LO_UV(ESRCH) LO_UV(ETIMEDOUT) LO_UV(ETXTBSY) LO_UV(EXDEV) LO_UV(ENODATA)
    LO_UV(ENOEXEC)
#undef LO_UV
    UV_ENOTSUP = -EOPNOTSUPP,
};

struct uv_loop_t;
struct uv_timespec_t { long tv_sec; long tv_nsec; };
struct uv_stat_t {
    uint64_t st_mode, st_nlink, st_size;
    uv_timespec_t st_atim, st_mtim;
};
struct uv_fs_t {
    ssize_t result = 0;
    uv_stat_t statbuf = {};
    char const * path = nullptr;
    char buffer[PATH_MAX] = {};
};
typedef void (*uv_fs_cb)(uv_fs_t *);

inline char const * uv_strerror(int error) { return std::strerror(-error); }
inline void uv_fs_req_cleanup(uv_fs_t *) {}

inline int lo_uv_result(uv_fs_t * req, ssize_t result) {
    req->result = result < 0 ? -errno : result;
    return static_cast<int>(req->result);
}
inline int lo_uv_stat(uv_fs_t * req, int result, struct stat const & st) {
    if (result < 0) return lo_uv_result(req, result);
    req->statbuf.st_mode = st.st_mode;
    req->statbuf.st_nlink = st.st_nlink;
    req->statbuf.st_size = static_cast<uint64_t>(st.st_size);
#ifdef __APPLE__
    req->statbuf.st_atim = { st.st_atimespec.tv_sec, st.st_atimespec.tv_nsec };
    req->statbuf.st_mtim = { st.st_mtimespec.tv_sec, st.st_mtimespec.tv_nsec };
#else
    req->statbuf.st_atim = { st.st_atim.tv_sec, st.st_atim.tv_nsec };
    req->statbuf.st_mtim = { st.st_mtim.tv_sec, st.st_mtim.tv_nsec };
#endif
    return 0;
}
inline int uv_fs_stat(uv_loop_t *, uv_fs_t * req, char const * path, uv_fs_cb) {
    uint64_t size = 0;
    if (lo_image_kind kind = lo_image_stat(path, &size)) {
        req->statbuf.st_mode = kind == LO_IMAGE_DIRECTORY ? S_IFDIR | 0555 : S_IFREG | 0444;
        req->statbuf.st_nlink = 1;
        req->statbuf.st_size = size;
        return 0;
    }
    struct stat st;
    return lo_uv_stat(req, ::stat(path, &st), st);
}
inline int uv_fs_lstat(uv_loop_t *, uv_fs_t * req, char const * path, uv_fs_cb) {
    struct stat st;
    return lo_uv_stat(req, ::lstat(path, &st), st);
}
inline int uv_fs_link(uv_loop_t *, uv_fs_t * req, char const * path, char const * to, uv_fs_cb) {
    return lo_uv_result(req, ::link(path, to));
}
inline int uv_fs_unlink(uv_loop_t *, uv_fs_t * req, char const * path, uv_fs_cb) {
    return lo_uv_result(req, ::unlink(path));
}
inline int uv_fs_mkstemp(uv_loop_t *, uv_fs_t * req, char const * pattern, uv_fs_cb) {
    std::strncpy(req->buffer, pattern, sizeof(req->buffer) - 1);
    req->path = req->buffer;
    return lo_uv_result(req, ::mkstemp(req->buffer));
}
inline int uv_fs_mkdtemp(uv_loop_t *, uv_fs_t * req, char const * pattern, uv_fs_cb) {
    std::strncpy(req->buffer, pattern, sizeof(req->buffer) - 1);
    req->path = req->buffer;
    return lo_uv_result(req, ::mkdtemp(req->buffer) ? 0 : -1);
}
inline int uv_os_tmpdir(char * buffer, size_t * size) {
    char const * dir = std::getenv("TMPDIR");
    std::string path = dir && *dir ? dir : "/tmp";
    while (path.size() > 1 && path.back() == '/') path.pop_back();
    if (path.size() + 1 > *size) return UV_ENOBUFS;
    std::memcpy(buffer, path.c_str(), path.size() + 1);
    *size = path.size();
    return 0;
}

/* for runtime/uv/net_addr.cpp */
inline int uv_inet_pton(int family, char const * text, void * address) { return ::inet_pton(family, text, address) == 1 ? 0 : UV_EINVAL; }
inline int uv_inet_ntop(int family, void const * address, char * text, size_t size) {
    return ::inet_ntop(family, address, text, static_cast<socklen_t>(size)) ? 0 : UV_ENOSPC;
}
struct uv_interface_address_t {
    char * name;
    char phys_addr[6];
    int is_internal;
    union { sockaddr_in address4; sockaddr_in6 address6; } address;
    union { sockaddr_in netmask4; sockaddr_in6 netmask6; } netmask;
};
inline int uv_interface_addresses(uv_interface_address_t **, int *) { return UV_ENOSYS; }
inline void uv_free_interface_addresses(uv_interface_address_t *, int) {}
