#!/usr/bin/env python3
"""`lean` for tests, run on an Android device: the app's engine, started over adb with the
environment the app gives it (LeanServer.spawn), so that diff_check.py and run_gates.py can
check levels with the device's engine (diff_check.py --lean-for, run_gates.py --device-lean).

  DEVICE_ADB='adb -s SERIAL' device_lean.py --server [ARGS ...]

LEAN_PATH and LEAN_SRC_PATH are passed on unchanged, so they must be the device's paths. The
host gets the same paths when install_emulate.py installs the APK's bundles with --dest
/data/data/app.leanoffline/files/lib. The server runs in the same directory as this process
(the game's directory, the same path on both), as root (run `adb root` first). stdin and stdout
are the server's, as with a local `lean`; when stdin closes, the server ends, and its workers
with it. DEVICE_LEAN_NATIVE can name the app's native library directory (otherwise asked from
the package manager).
"""
import os, shlex, subprocess, sys

APP = "app.leanoffline"
FILES = f"/data/data/{APP}/files"
CACHE = f"/data/data/{APP}/cache"


def main():
    adb = shlex.split(os.environ.get("DEVICE_ADB", "adb"))
    native = os.environ.get("DEVICE_LEAN_NATIVE")
    if not native:
        out = subprocess.run(adb + ["shell", f"pm path {APP}"], stdin=subprocess.DEVNULL,
                             capture_output=True, text=True, check=True).stdout
        native = out.strip().splitlines()[0].removeprefix("package:").rsplit("/", 1)[0] + "/lib/arm64"
    exe = f"{native}/liblean.so"
    env = {"LEAN_PATH": os.environ.get("LEAN_PATH", ""),
           "LEAN_SRC_PATH": os.environ.get("LEAN_SRC_PATH", ""),
           "LEAN_WORKER_PATH": exe, "LD_LIBRARY_PATH": native,
           "HOME": FILES, "TMPDIR": f"{CACHE}/tmp", "TZ": f":{FILES}/tz/UTC"}
    q = shlex.quote
    # `export`, not `env K=V`: the app's install path can contain `=`
    cmd = (f"cd {q(os.getcwd())} || exit 127; mkdir -p {q(env['TMPDIR'])} || exit 127; "
           + " ".join(f"export {k}={q(v)};" for k, v in env.items())
           + f" exec {q(exe)} " + " ".join(q(x) for x in sys.argv[1:]))
    os.execvp(adb[0], adb + ["shell", "-T", cmd])


if __name__ == "__main__":
    main()
