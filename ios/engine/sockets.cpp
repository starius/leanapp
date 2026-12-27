// Functions of Std.Internal.UV that Lean's runtime lacks in its variant without libuv. They must
// be there for linking; nothing in the app uses sockets.
#include <lean/lean.h>

#define LO_NO_SOCKETS(NAME) \
    extern "C" LEAN_EXPORT lean_obj_res NAME(b_lean_obj_arg) { \
        return lean_io_result_mk_error(lean_mk_io_user_error(lean_mk_string("sockets are not available in the app"))); \
    }
LO_NO_SOCKETS(lean_uv_tcp_wait_readable)
LO_NO_SOCKETS(lean_uv_tcp_cancel_recv)
LO_NO_SOCKETS(lean_uv_tcp_try_accept)
LO_NO_SOCKETS(lean_uv_udp_wait_readable)
LO_NO_SOCKETS(lean_uv_udp_cancel_recv)
