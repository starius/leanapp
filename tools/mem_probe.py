#!/usr/bin/env python3
"""Memory of the app's engine on a device while it checks levels as the app does.

  DEVICE_ADB='adb -s SERIAL' mem_probe.py --game GAME_DIR --lean-path LP
      [--arg -Dk=v ...] [--rounds 2] [--idle 60] [--levels N] [--out mem.json]

One shared session (check_level.SharedSession through device_lean.py), every level's reference
solution in game order, `--rounds` times; after every check it samples every liblean.so process
on the device: VmSize, VmRSS, RssAnon, RssFile, VmHWM (/proc/PID/status), Pss and Pss_Anon
(/proc/PID/smaps_rollup), and the number of mappings (/proc/PID/maps). Then it waits `--idle`
seconds and samples again (memory kept after idle), closes the session and reports Lean
processes still running 30 seconds later. GAME_DIR and LP are paths on the device,
which the host has too (install_emulate.py --dest /data/data/app.leanoffline/files/lib).
"""
import argparse, json, os, shlex, subprocess, sys, time
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
from check_level import SharedSession  # noqa: E402
from diff_check import cases_for, level_inventory, level_meta, levels_of  # noqa: E402


def adb_shell(cmd):
    adb = shlex.split(os.environ.get("DEVICE_ADB", "adb"))
    return subprocess.run(adb + ["shell", cmd], stdin=subprocess.DEVNULL, capture_output=True, text=True).stdout


SAMPLE = r"""for p in $(pidof liblean.so); do
  echo "P $p $(cut -d' ' -f4 /proc/$p/stat) $(wc -l < /proc/$p/maps)"
  grep -E '^(VmSize|VmRSS|RssAnon|RssFile|VmHWM):' /proc/$p/status
  grep -E '^(Pss|Pss_Anon):' /proc/$p/smaps_rollup
done"""


def sample():
    procs, cur = {}, None
    for line in adb_shell(SAMPLE).splitlines():
        parts = line.split()
        if parts and parts[0] == "P":
            cur = {"pid": int(parts[1]), "ppid": int(parts[2]), "maps": int(parts[3])}
            procs[cur["pid"]] = cur
        elif cur is not None and len(parts) >= 2 and parts[0].endswith(":"):
            cur[parts[0][:-1]] = int(parts[1])  # kB
    return list(procs.values())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--game", required=True)
    ap.add_argument("--lean-path", required=True)
    ap.add_argument("--arg", action="append", default=[])
    ap.add_argument("--rounds", type=int, default=2)
    ap.add_argument("--idle", type=int, default=60)
    ap.add_argument("--levels", type=int, default=0, help="only the first N levels")
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    game = Path(a.game)
    levels = levels_of(game)
    if a.levels:
        levels = levels[: a.levels]
    if pids := adb_shell("pidof liblean.so").split():
        sys.exit(f"Lean is already running on the device: {pids}")
    sess = SharedSession(game, str(TOOLS / "device_lean.py"), a.lean_path, str(game), a.arg)
    log = []
    t0 = time.time()
    try:
        for rnd in range(a.rounds):
            for w, l in levels:
                ref = cases_for(game, w, l).get("ref") or []
                if not ref:
                    continue
                t = time.time()
                try:
                    res = sess.check(w, l, ref, inventory=level_inventory(level_meta(game, w, l)))
                    ok = bool((res or {}).get("completed"))
                except Exception as e:  # noqa: BLE001
                    ok = f"ERROR {e}"[:200]
                log.append({"round": rnd, "level": f"{w}/{l}", "completed": ok, "s": round(time.time() - t, 2),
                            "at": round(time.time() - t0, 1), "procs": sample()})
                print(f"{rnd} {w}/{l} {ok} {log[-1]['s']}s", flush=True)
        time.sleep(a.idle)
        log.append({"round": "idle", "at": round(time.time() - t0, 1), "procs": sample()})
    finally:
        sess.close()
    # Lean ends when its input closes, not at once: as run_gates.py, allow it 30 seconds
    closed = time.time()
    while (left := adb_shell("pidof liblean.so").split()) and time.time() - closed < 30:
        time.sleep(1)
    ended_after = round(time.time() - closed, 1)

    def peak(key, role):
        vals = [p.get(key, 0) for e in log for p in e["procs"] if role(p, e)]
        return max(vals) if vals else None
    # the server's children are its workers; the server is the process whose parent is not Lean
    pids = {p["pid"] for e in log for p in e["procs"]}
    worker = lambda p, e: p["ppid"] in pids  # noqa: E731
    server = lambda p, e: p["ppid"] not in pids  # noqa: E731
    summary = {"levels": len(levels), "rounds": a.rounds, "checks": sum(1 for e in log if e["round"] != "idle"),
               "failed": [e["level"] for e in log if e.get("completed") is not True and e["round"] != "idle"],
               "seconds_total": round(sum(e.get("s", 0) for e in log), 1),
               "left_running": left, "seconds_to_end": None if left else ended_after}
    for role, f in [("worker", worker), ("server", server)]:
        summary[role] = {k: peak(k, f) for k in ["maps", "VmSize", "VmRSS", "RssAnon", "RssFile", "VmHWM", "Pss", "Pss_Anon"]}
    last = [e for e in log if e["round"] != "idle"][-1]["procs"]
    idle = log[-1]["procs"]
    summary["after_last_check"] = [{k: p.get(k) for k in ["pid", "maps", "VmSize", "VmRSS", "RssAnon", "Pss", "Pss_Anon"]} for p in last]
    summary["after_idle"] = [{k: p.get(k) for k in ["pid", "maps", "VmSize", "VmRSS", "RssAnon", "Pss", "Pss_Anon"]} for p in idle]
    print(json.dumps(summary, indent=1))
    if a.out:
        Path(a.out).write_text(json.dumps({"summary": summary, "log": log}, indent=1))


if __name__ == "__main__":
    main()
