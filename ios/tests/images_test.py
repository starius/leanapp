#!/usr/bin/env python3
"""The unpacked libraries over several starts of the app: kept, put elsewhere when their address is
in use, and unpacked again when the app ended in between.

  images_test.py --lib FILE --bundles DIR --content DIR --data DIR

DATA must not exist. Each start is a process of its own.
"""
import argparse
import ctypes
import json
import os
import queue
import signal
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from engine import Engine, Session  # noqa: E402

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
for name in ("lib", "bundles", "content", "data"):
    ap.add_argument("--" + name, type=Path, required=True)
ap.add_argument("--start", help="for this script itself: occupy these addresses and check a proof")
args = ap.parse_args()
images = args.data / "images"


def places():
    """key -> (address, size)"""
    found = {}
    for p in images.glob("*.idx"):
        base, size = p.read_text().split("\n")[1].split()
        found[p.stem] = (int(base), int(size))
    return found


def one_start():
    libc = ctypes.CDLL(None, use_errno=True)
    libc.mmap.restype = ctypes.c_void_p
    libc.mmap.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_long]
    for address in json.loads(args.start):
        # PROT_NONE; MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED_NOREPLACE (Linux)
        assert libc.mmap(address, 1 << 16, 0, 0x100022, -1, 0) == address, hex(address)
    index = json.loads((args.bundles / "index.json").read_text())
    events = queue.Queue()
    begin = time.monotonic()
    engine = Engine(args.lib, args.bundles, args.data, events.put)
    game = next(g for g in index["games"] if f"{g['owner']}/{g['repo']}".lower() == "leanprover-community/nng4")
    folder = args.content / "tree" / game["dir"]
    level = json.loads((folder / ".lake/gamedata/level__Tutorial__1.json").read_text())
    source = (folder / (level["module"].replace(".", "/") + ".lean")).read_text()
    name = json.loads((folder / ".lake/gamedata/game.json").read_text())["name"]
    session = Session(engine, events, index, game, "file:///content/x.lean")
    unpacked = bool(session.progress)
    found = session.check(f"import GameServer\n{source}\n\nRunner {json.dumps(name)} \"Tutorial\" 1 "
                          "(difficulty := 2) (inventory := []) := by\n  rfl\n")
    session.stop()
    errors = [d["message"] for d in found if d.get("severity") == 1]
    print("RESULT", json.dumps({"unpacked": unpacked, "errors": errors, "seconds": round(time.monotonic() - begin, 1)}), flush=True)
    os._exit(0)


def start(occupied=(), kill_after=None):
    p = subprocess.Popen([sys.executable, *sys.argv, "--start", json.dumps(list(occupied))], stdout=subprocess.PIPE, text=True)
    if kill_after is not None:
        time.sleep(kill_after)
        p.send_signal(signal.SIGKILL)
        p.wait()
        return None
    out = p.communicate()[0]
    line = next((x for x in out.split("\n") if x.startswith("RESULT ")), None)
    assert p.returncode == 0 and line, f"code {p.returncode}: {out[-3000:]}"
    result = json.loads(line[7:])
    assert not result["errors"], result
    return result


def main():
    assert not args.data.exists(), f"{args.data} exists"
    first = start()
    before = places()
    print("first start:", first, len(before), "images")
    assert first["unpacked"] and before

    again = start()
    print("second start:", again)
    assert not again["unpacked"] and places() == before

    # addresses in the middle of every image but the empty ones
    moved = start([base + (size // 2 & ~0xffff) for base, size in before.values() if size > 1 << 17])
    after = places()
    changed = [k for k in before if before[k] != after[k]]
    print("addresses in use:", moved, len(changed), "images moved")
    assert not moved["unpacked"] and len(changed) == sum(size > 1 << 17 for _, size in before.values())
    ranges = sorted((base, base + size) for base, size in after.values() if size)
    assert all(a[1] <= b[0] for a, b in zip(ranges, ranges[1:])), ranges

    third = start()
    print("after that:", third)
    assert not third["unpacked"] and places() == after

    # the app ends while it moves an image: its index has no address then
    key = max(after, key=lambda k: after[k][1])
    index = images / f"{key}.idx"
    index.write_text(index.read_text().replace(f"\n{after[key][0]} ", "\n0 ", 1))
    repaired = start()
    print("an image without an address:", repaired)
    assert repaired["unpacked"]

    # the app ends while it unpacks
    for seconds in (0.5, 1, 2, 3, 4, 5, 6):
        for p in images.glob("*"):
            p.unlink()
        start(kill_after=seconds)
        left = len(places())
        result = start()
        print(f"ended after {seconds} s with {left} images:", result)
        assert len(places()) == len(before)
    print("all right")


if args.start:
    one_start()
main()
