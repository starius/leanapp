#!/usr/bin/env python3
"""Compile Lean's file worker for use inside an app's process, with nothing but a C compiler.

  build.py --target TARGET --sources DIR --out DIR [--app DIR]

TARGET: iphoneos, iphonesimulator (on a Mac, with Xcode's compiler) or linux (for the tests).
--sources: Lean's C code and C++ runtime and the libraries (nix/ios-engine-sources.nix).

Writes OUT/build.ninja and runs it. With --app (ios/app) the result is the app's executable
OUT/LeanOffline; without it OUT/liblean-offline.so.
"""
import argparse
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MIN_IOS = "17.0"

# the runtime's sources for libuv and OpenSSL, which have a variant without these libraries
WITHOUT_LIBRARIES = ["runtime/init_module.cpp", "runtime/libuv.cpp", "runtime/openssl.cpp"]
# not part of the engine: the allocator with mimalloc and Lean's command line
NOT_USED = {"runtime/mimalloc.cpp", "util/shell.cpp"}


def cxx_sources(src):
    """The C++ files that src/CMakeLists.txt of Lean compiles for the runtime and the kernel."""
    files = sorted(p.relative_to(src).as_posix() for p in src.rglob("*.cpp"))
    return [f for f in files if f not in NOT_USED]


def toolchain(target):
    """(C compiler, C++ compiler, common flags)"""
    if target == "linux":
        return ["clang"], ["clang++"], ["-fPIC", "-ftls-model=initial-exec"]

    def xcrun(*args):
        return subprocess.run(["/usr/bin/xcrun", "--sdk", target, *args], check=True,
                              stdout=subprocess.PIPE, text=True).stdout.strip()

    sdk = xcrun("--show-sdk-path")
    suffix = "-simulator" if target == "iphonesimulator" else ""
    print(f"SDK: {sdk}\n{subprocess.run([xcrun('--find', 'clang'), '--version'], stdout=subprocess.PIPE, text=True).stdout}")
    return [xcrun("--find", "clang")], [xcrun("--find", "clang++")], \
        ["-target", f"arm64-apple-ios{MIN_IOS}{suffix}", "-isysroot", sdk]


def quote(args):
    """A command for ninja, which gives it to the shell"""
    return " ".join(shlex.quote(str(a)) for a in args).replace("$", "$$")


def path(p):
    """A path for ninja"""
    return str(p).replace("$", "$$").replace(" ", "$ ").replace(":", "$:")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--target", required=True, choices=["iphoneos", "iphonesimulator", "linux"])
    for name in ("sources", "out"):
        ap.add_argument("--" + name, type=Path, required=True)
    ap.add_argument("--app", type=Path)
    ap.add_argument("--jobs", type=int, default=os.cpu_count())
    ap.add_argument("--optimize", default="-O2", help="for Lean's generated C code (default: -O2)")
    args = ap.parse_args()
    out = args.out.resolve()
    lean_c, worker_c, mini_gmp, xz = (args.sources.resolve() / d for d in ("lean-c", "worker-c", "mini-gmp", "xz"))
    out.mkdir(parents=True, exist_ok=True)

    # the patched copy of the runtime; written only if it changed, for repeated builds
    src = out / "src"
    fresh = out / "src.new"
    shutil.rmtree(fresh, ignore_errors=True)
    shutil.copytree(lean_c / "src", fresh)
    for p in [fresh, *fresh.rglob("*")]:
        p.chmod(p.stat().st_mode | 0o200)
    subprocess.run([sys.executable, HERE / "patch-lean.py", fresh], check=True)
    for p in fresh.rglob("*"):
        old = src / p.relative_to(fresh)
        if p.is_file() and not (old.is_file() and old.read_bytes() == p.read_bytes()):
            old.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, old)
    shutil.rmtree(fresh)

    cc, cxx, target = toolchain(args.target)
    lean_defs = ["-DLEAN_MULTI_THREAD", "-DLEAN_USE_GMP", "-DLEAN_EXPORTING", "-DLEAN_MMAP",
                 '-DLEAN_BUILD_TYPE="Release"', "-DNDEBUG", "-ffp-contract=off"]
    includes = ["-I" + str(p) for p in (HERE, src, lean_c / "include", mini_gmp, xz / "linux/include/linux")]
    quiet = ["-Wno-unused-command-line-argument"]
    # C++ exceptions pass through Lean's compiled functions
    c_flags = [*target, *quiet, "-std=gnu11", "-fexceptions", "-ffp-contract=off", args.optimize, "-DNDEBUG", *includes]
    cxx_flags = [*target, *quiet, "-std=c++20", "-O3", *lean_defs, *includes]
    xz_flags = [*target, "-std=gnu11", "-O3", "-DNDEBUG", *includes, f"-I{xz}/userspace"]

    lines = ["ninja_required_version = 1.8", f"builddir = {path(out)}",
             "rule cc", f"  command = {quote(cc)} $flags -MMD -MF $out.d -c $in -o $out", "  depfile = $out.d",
             "  deps = gcc", "  description = CC $name",
             "rule cxx", f"  command = {quote(cxx)} $flags -MMD -MF $out.d -c $in -o $out", "  depfile = $out.d",
             "  deps = gcc", "  description = CXX $name"]
    objects = []

    def compile_file(rule, source, name, flags):
        obj = f"{out}/obj/{name}.o"
        lines.append(f"build {path(obj)}: {rule} {path(source)}\n  flags = {quote(flags)}\n  name = {name}")
        objects.append(obj)

    for p in sorted((lean_c / "stdlib").rglob("*.c")):
        compile_file("cc", p, "stdlib/" + p.relative_to(lean_c / "stdlib").as_posix(), c_flags)
    for p in sorted(worker_c.glob("*.c")):
        compile_file("cc", p, "stdlib/" + p.name, c_flags)
    for f in cxx_sources(src):
        extra = ["-DLEAN_EMSCRIPTEN"] if f in WITHOUT_LIBRARIES or f.startswith("runtime/uv/") and f != "runtime/uv/net_addr.cpp" else []
        compile_file("cxx", src / f, f, cxx_flags + extra)
    for p in sorted(HERE.glob("*.cpp")):
        compile_file("cxx", p, "engine/" + p.name, cxx_flags + ["-Wall", "-Wextra", "-Wno-unused-parameter"])
    compile_file("cc", mini_gmp / "mini-gmp.c", "mini-gmp.c", [*target, "-std=gnu11", "-O3", "-DNDEBUG"])
    for name in ("xz_crc32.c", "xz_dec_stream.c", "xz_dec_lzma2.c"):
        compile_file("cc", xz / "linux/lib/xz" / name, name, xz_flags)

    if args.target == "linux":
        result = out / "liblean-offline.so"
        link = [*cxx, "-shared", "-Wl,--no-undefined", "-Wl,-Bsymbolic", "-fuse-ld=lld", "-lpthread", "-ldl"]
    else:
        result = out / "LeanOffline"
        if not args.app:
            ap.error("--app is needed for iOS")
        for p in sorted(args.app.resolve().glob("*.mm")):
            compile_file("cxx", p, "app/" + p.name, [*target, "-std=c++20", "-O2", "-fobjc-arc", "-Wall",
                                                      "-Werror=objc-method-access", f"-I{HERE}"])
        # Lean's interpreter finds compiled functions by name: they are exported and not stripped.
        # The tools that sign the app for its owner replace the empty signature.
        link = [*cxx, *target, "-Wl,-export_dynamic", "-Wl,-dead_strip_dylibs", "-Wl,-headerpad,0x4000",
                "-Wl,-adhoc_codesign", "-fobjc-link-runtime",
                "-framework", "UIKit", "-framework", "WebKit", "-framework", "Foundation",
                "-framework", "CoreGraphics"]
    # first what is written for this app or adapted, as problems are likeliest there: Lean's C code
    # takes most of the time
    order = sorted(objects, key=lambda o: (not o.startswith((f"{out}/obj/app/", f"{out}/obj/engine/")), o.startswith(f"{out}/obj/stdlib/")))
    lines += ["rule link", f"  command = {quote(link)} -o $out @$out.rsp", "  rspfile = $out.rsp",
              "  rspfile_content = $in", "  description = LINK $out",
              f"build {path(result)}: link {' '.join(map(path, order))}", f"default {path(result)}", ""]
    (out / "build.ninja").write_text("\n".join(lines))
    subprocess.run(["ninja", "-f", out / "build.ninja", f"-j{args.jobs}", "-k20"], check=True)  # several problems at once
    print(f"{result}: {result.stat().st_size / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
