#!/usr/bin/env python3
"""Differential proof-check test: run the same `Game.checkProof` cases against several library
trees (e.g. the stock one and a slimmed one) and report every difference.

For each level of the game it checks:
  ref      the level's reference solution (from the `Statement` block, hints and branches removed)
  hovers   the same with hover information (types and docstrings of identifiers) requested
  half     the first half of the reference solution's steps (unsolved goals, hints)
  wrong    `exact foo` (unknown identifier)
  simp, decide, omega, rfl, trivial   single tactics (inventory restrictions, core automation)

  diff_check.py --game DIR --lean LEAN --variant stock=P1:P2 --variant slim=Q1:Q2
                [--arg -Dk=v ...] [--jobs 12] [--levels World/N,...] [--out results.json]

The first variant is the reference. Fails closed: exits 1 if any case differs, any check raises
(server crash, RPC error, timeout) in any variant, or a level's reference solution cannot be
extracted or does not complete in the reference variant.
"""
import argparse, json, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_level import run_check  # noqa: E402


# lean4game commands (and common Lean ones) that can follow a level's proof
COMMAND = re.compile(
    r"(Disabled|New|Only)(Hidden)?(Tactic|Theorem|Lemma|Definition)\b|(Theorem|Lemma)Tab\b|"
    r"(Theorem|Lemma|Tactic|Definition)Doc\b|(Conclusion|Introduction|Statement|Title|Level|World)\b|"
    r"(attribute|open|namespace|end|section|theorem|lemma|def|example|instance)\b")


def strip_string(text, i):
    """Index just past the Lean string literal starting at text[i] == '"'."""
    i += 1
    while i < len(text):
        if text[i] == "\\":
            i += 2
            continue
        if text[i] == '"':
            return i + 1
        i += 1
    return i


def strip_comments(text):
    """`text` without Lean comments (`-- …` and nested `/- … -/`), keeping string literals."""
    out, i, depth = [], 0, 0
    while i < len(text):
        if depth:
            if text.startswith("/-", i):
                depth, i = depth + 1, i + 2
            elif text.startswith("-/", i):
                depth, i = depth - 1, i + 2
            else:
                if text[i] == "\n":
                    out.append("\n")  # keep the line structure
                i += 1
        elif text.startswith("/-", i):
            depth, i = 1, i + 2
        elif text.startswith("--", i):
            j = text.find("\n", i)
            i = len(text) if j < 0 else j
        elif text[i] == '"':
            j = strip_string(text, i)
            out.append(text[i:j])
            i = j
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


def reference_solution(source):
    """Tactic lines of the `Statement ... := by` proof, without comments, `Hint` and `Branch`."""
    m = re.search(r"^Statement\b.*?:=\s*by[ \t]*\n", source, re.S | re.M)
    if not m:
        return None
    lines = []
    for line in strip_comments(source[m.end():]).split("\n"):
        # the proof ends at the next command, which may be indented too
        if line.strip() and (not line.startswith(" ") or COMMAND.match(line.strip())):
            break
        lines.append(line)
    text = "\n".join(lines)
    # remove Hint commands (their string may span lines)
    out, i = [], 0
    for h in re.finditer(r"\bHint\b", text):
        if h.start() < i:
            continue
        j = text.find('"', h.end())
        if j < 0:
            break
        out.append(text[i:h.start()])
        i = strip_string(text, j)
    out.append(text[i:])
    text = "".join(out)
    # remove Branch blocks (the line and everything indented deeper)
    kept, skip_indent = [], None
    for line in text.split("\n"):
        indent = len(line) - len(line.lstrip())
        if skip_indent is not None:
            if not line.strip() or indent > skip_indent:
                continue
            skip_indent = None
        if line.strip() == "Branch":
            skip_indent = indent
            continue
        if line.strip() == "· Branch":  # a branch as the first tactic of a bullet
            skip_indent = indent + 2
            kept.append(line[:indent] + "·")
            continue
        kept.append(line)
    lines = [l.rstrip() for l in kept if l.strip()]
    # bullets that only held hints are now empty: drop "·" lines without content below
    base = min(len(l) - len(l.lstrip()) for l in lines) if lines else 0
    lines = [l[base:] for l in lines]
    # steps: each top-level line starts one, deeper lines continue it
    steps = []
    for l in lines:
        if l.startswith(" ") and steps:
            steps[-1] += "\n" + l
        else:
            steps.append(l)
    return steps


def cases_for(game, world, level):
    gd = game / ".lake" / "gamedata"
    meta = json.loads((gd / f"level__{world}__{level}.json").read_text())
    src = (game / (meta["module"].replace(".", "/") + ".lean")).read_text()
    ref = reference_solution(src)
    cases = {"ref": ref or [], "hovers": ref or []}
    if ref and len(ref) > 1:
        cases["half"] = ref[: len(ref) // 2]
    cases["wrong"] = ["exact foo"]
    for t in ["simp", "decide", "omega", "rfl", "trivial"]:
        cases[t] = [t]
    return cases


def levels_of(game):
    out = []
    for f in sorted((game / ".lake" / "gamedata").glob("level__*__*.json")):
        _, world, level = f.stem.split("__")
        out.append((world, int(level)))
    return out


def normalize(res):
    """The result as canonical JSON. A hint's `varNames` (hint variable -> player variable) is
    sorted when its hint variables are distinct: the game server lists it in the iteration order
    of a hash map keyed by Lean's internal variable ids, which depend on how many fresh names
    elaboration used before (e.g. fewer library declarations to try), and the client only looks
    names up in it. With a repeated name the order decides the lookup, so it is kept."""
    def walk(x):
        if isinstance(x, dict):
            vn = x.get("varNames")
            if isinstance(vn, list) and len({v[0] for v in vn}) == len(vn):
                x = dict(x, varNames=sorted(vn))
            return {k: walk(v) for k, v in x.items()}
        if isinstance(x, list):
            return [walk(v) for v in x]
        return x
    return json.dumps(walk(res), sort_keys=True, ensure_ascii=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--game", required=True)
    ap.add_argument("--lean", required=True)
    ap.add_argument("--variant", action="append", required=True, help="name=LEAN_PATH")
    ap.add_argument("--arg", action="append", default=[])
    ap.add_argument("--jobs", type=int, default=12)
    ap.add_argument("--levels", default="")
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    game = Path(a.game).resolve()
    variants = [v.split("=", 1) for v in a.variant]
    if len(variants) < 2 or len({n for n, _ in variants}) != len(variants):
        sys.exit("need at least two distinctly named variants")
    levels = levels_of(game)
    if a.levels:
        want = {tuple(x.split("/")) for x in a.levels.split(",")}
        levels = [(w, l) for w, l in levels if (w, str(l)) in want]
    if not levels:
        sys.exit("no levels selected")

    jobs = []
    for world, level in levels:
        for case, steps in cases_for(game, world, level).items():
            for name, path in variants:
                jobs.append((world, level, case, steps, name, path))

    def run(job):
        world, level, case, steps, name, path = job
        t = time.time()
        try:
            res, _, _ = run_check(game, world, level, steps, mode="lean", lean=a.lean, lean_path=path,
                                  src_path=str(game), cwd=str(game), args=a.arg,
                                  hovers=case == "hovers")
            out = normalize(res)
        except Exception as e:  # noqa: BLE001 - recorded, and fails the run
            res, out = None, "ERROR " + str(e)[:500]
        return (world, level, case, name), (res, out, time.time() - t)

    t0 = time.time()
    results = {}
    with ThreadPoolExecutor(a.jobs) as ex:
        for i, (key, val) in enumerate(ex.map(run, jobs)):
            results[key] = val
            if (i + 1) % 50 == 0:
                print(f"  {i + 1}/{len(jobs)} checks, {time.time() - t0:.0f}s", file=sys.stderr)

    bad = 0
    ref_name = variants[0][0]
    summary = {"levels": len(levels), "checks": len(jobs), "differences": [], "ref_failures": [],
               "errors": [], "seconds": {}}
    for (world, level, case, name), (_, out, _) in results.items():
        if out.startswith("ERROR "):
            summary["errors"].append({"level": f"{world}/{level}", "case": case, "variant": name,
                                      "error": out[6:300]})
    for world, level in levels:
        for case in cases_for(game, world, level):
            base = results[(world, level, case, ref_name)]
            if case == "ref" and not (base[0] or {}).get("completed"):
                summary["ref_failures"].append(f"{world}/{level}")  # also: nothing extracted
            for name, _ in variants[1:]:
                other = results[(world, level, case, name)]
                if other[1] != base[1]:
                    bad += 1
                    summary["differences"].append({"level": f"{world}/{level}", "case": case,
                                                   "variant": name, ref_name: base[1][:600],
                                                   name: other[1][:600]})
    for name, _ in variants:
        ts = [v[2] for k, v in results.items() if k[3] == name]
        summary["seconds"][name] = round(sum(ts) / len(ts), 2)
    completed = sum(1 for k, v in results.items() if k[2] == "ref" and k[3] == ref_name
                    and (v[0] or {}).get("completed"))
    summary["ref_completed"] = completed
    print(json.dumps({k: v for k, v in summary.items() if k != "differences"}, indent=1))
    for d in summary["differences"][:20]:
        print(json.dumps(d, ensure_ascii=False, indent=1))
    if a.out:
        Path(a.out).write_text(json.dumps(summary, indent=1, ensure_ascii=False))
    for e in summary["errors"][:10]:
        print(json.dumps(e, ensure_ascii=False))
    sys.exit(1 if bad or summary["ref_failures"] or summary["errors"] else 0)


if __name__ == "__main__":
    main()
