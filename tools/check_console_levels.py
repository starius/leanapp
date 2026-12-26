#!/usr/bin/env python3
"""Check with native Lean that every level opens in the console (content/console_levels.py): the
document that the console checks has no errors with the level's own solution as the proof, and
with an empty proof its only error is the unsolved goal.

  check_console_levels.py --content CONTENT_DIR --levels DIR --lean LEAN [--game OWNER/REPO ...]
                          [--jobs N] --output RESULTS.json

DIR is the output of console_levels.py for CONTENT_DIR. This checks the documents with native Lean,
not the console on Android or in a browser.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from diff_check import level_meta, reference_solution

# between two commands of the console's document (ConsoleSession.SEPARATOR, web/runtime/console.mjs)
MARKER = "«console»"
SEPARATOR = f'#print "{MARKER}"\n#print "{MARKER}"'


def document(code, proof):
    """The console's document for a level with the steps of `proof`"""
    statement = "\n".join([code["statement"]] + ["  " + line for step in proof for line in step.split("\n")])
    body = f"\n\n{SEPARATOR}\n\n".join(c for c in (code["setup"], statement) if c)
    return "\n\n".join(p for p in (code["header"], body) if p) + "\n"


def run(lean, tree, game, text):
    env = dict(os.environ, LEAN_PATH=":".join(str(tree / p) for p in game["leanPath"]))
    options = ["-D" + k + "=" + (str(v).lower() if isinstance(v, bool) else str(v))
               for k, v in game.get("options", {}).items()]
    with tempfile.TemporaryDirectory() as d:
        file = Path(d) / "Console.lean"
        file.write_text(text)
        p = subprocess.run([lean, "--json", *options, str(file)], cwd=d, env=env, capture_output=True, text=True)
    messages = [json.loads(line) for line in p.stdout.splitlines() if line.startswith("{")]
    if p.returncode not in (0, 1) or p.stderr.strip():
        messages.append({"severity": "error", "data": f"exit {p.returncode}: {p.stderr[-2000:]}"})
    return messages


def check(lean, tree, game, world, number, code):
    meta = level_meta(tree / game["dir"], world, number)
    source = (tree / game["dir"] / (meta["module"].replace(".", "/") + ".lean")).read_text()
    problems = []
    solved = run(lean, tree, game, document(code, reference_solution(source, meta["statementName"]) or []))
    problems += [f"solved: {m['data']}" for m in solved if m["severity"] == "error"]
    # both markers: Lean read the setup and the statement as separate commands
    if code["setup"] and sum(m["data"] == MARKER for m in solved) != 2:
        problems.append("the statement is not a command of its own")
    empty = run(lean, tree, game, document(code, []))
    errors = [m["data"] for m in empty if m["severity"] == "error"]
    if len(errors) != 1 or not errors[0].startswith("unsolved goals"):
        problems.append(f"empty: {errors}")
    return {"level": f"{world}/{number}", "passed": not problems,
            "goal": errors[0] if errors else None, **({"problems": problems} if problems else {})}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--content", type=Path, required=True)
    ap.add_argument("--levels", type=Path, required=True)
    ap.add_argument("--lean", required=True)
    ap.add_argument("--game", action="append", default=[])
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--output", type=Path, required=True)
    a = ap.parse_args()
    wanted = {g.lower() for g in a.game}
    games = [g for g in json.loads((a.content / "games.json").read_text())
             if not wanted or f"{g['owner']}/{g['repo']}".lower() in wanted]
    if not games or (wanted and len(games) != len(wanted)):
        ap.error("unknown or empty game selection")
    report = []
    with ThreadPoolExecutor(a.jobs) as pool:
        for game in games:
            gid = f"{game['owner']}/{game['repo']}"
            levels = json.loads((a.levels / f"{gid.lower()}.json").read_text())
            results = list(pool.map(
                lambda job: check(a.lean, a.content / "tree", game, *job),
                [(world, i + 1, code) for world, codes in levels.items() for i, code in enumerate(codes) if code]))
            failed = [r for r in results if not r["passed"]]
            report.append({"game": gid, "passed": not failed, "levels": results})
            a.output.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n")
            print(f"{gid}: {len(results) - len(failed)} of {len(results)} levels", flush=True)
            for r in failed:
                print(f"  {r['level']}: {' | '.join(r['problems'])[:400]}", flush=True)
    return 0 if all(g["passed"] for g in report) else 1


if __name__ == "__main__":
    sys.exit(main())
