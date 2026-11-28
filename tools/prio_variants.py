#!/usr/bin/env python3
"""Checks a tactic-priority patch (content/patches/*/tactic-priority.patch): the game built
without it (the reference) and with it must behave the same, except for errors the unpatched
game lost. Each variant is a game workspace, built with Lake; its checks run in it (Lean's
server sets itself up with the workspace's Lake configuration, as on the game server).

Cases, per level:
  * the gates' cases (diff_check.cases_for: the reference solution, its prefixes, wrong proofs,
    inventory probes, fixtures);
  * for each step of the reference whose tactic is one of KEYWORDS (those the patch gives
    priority): the step alone on the initial goal (`alone`), the solution up to it and the
    step again (`twice`), and the solution before it with the step's argument replaced by an
    unknown name `zzz` (`unknown`).

The results must be identical, except where the unpatched game lost an error: no error, the
warning "declaration uses `sorry`", while the patched game reports an error (listed for review,
`lost_errors`, also counted by message); or at a command that fails in both, where the patched
game may add errors the unpatched one lost, drop a duplicate message, and show other goals after
the failure (`explain`). Every other difference, and a reference solution that does not complete
in either variant, fails.

  prio_variants.py --variant unpatched=DIR --variant patched=DIR --keywords rw,use,...
                   [--fixtures level_fixtures.json --game-id OWNER/REPO --commit C]
                   [--kinds K --imports I] [--arg -Dx=y ...] [--jobs N] [--out FILE]
"""
import argparse, json, os, re, subprocess, sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import diff_check  # noqa: E402
from check_level import run_check  # noqa: E402
from diff_check import (DIFFICULTY, cases_for, level_inventory, level_meta, levels_of,  # noqa: E402
                        normalize, reference_solution)


def head(step):
    m = re.match(r"[\s·.]*([A-Za-z_][A-Za-z0-9_'!?]*)", step)
    return m.group(1) if m else ""


def unknown(step, kw):
    rest = step.strip().lstrip("·.").strip()[len(kw):]
    if not rest.strip():
        return None
    return "rw [zzz]" if kw == "rw" else f"{kw} zzz"


def diags(res):
    return [d for s in (res or {}).get("steps", []) for d in s.get("diagnostics", [])]


def lost_error(ref, new):
    r, n = diags(ref), diags(new)
    return (not any(d.get("severity") == 1 for d in r)
            and any("declaration uses `sorry`" in d.get("message", "") for d in r)
            and any(d.get("severity") == 1 for d in n))


def explain(ref, new):
    """Why the patched result NEW differs from the unpatched REF, if acceptably: at steps with
    errors in both, errors it adds (REF's messages are all there) or a duplicate message it
    drops, and the goals after such a failed command; the other steps identical. None if not."""
    if ref is None or new is None or len(ref["steps"]) != len(new["steps"]):
        return None
    def has_error(step):
        return any(m["severity"] == 1 for m in step["diagnostics"])
    kinds = set()
    for x, y in zip(ref["steps"], new["steps"]):
        if x == y:
            continue
        if not (has_error(x) and has_error(y)):
            return None
        mx = Counter((m["severity"], m["message"]) for m in x["diagnostics"])
        my = Counter((m["severity"], m["message"]) for m in y["diagnostics"])
        if mx != my:
            if all(v <= my[k] for k, v in mx.items()) and all(k[0] == 1 for k in my - mx):
                kinds.add("errors added")
            elif all(v <= mx[k] for k, v in my.items()) and set(mx) == set(my):
                kinds.add("duplicate dropped")
            else:
                return None
        if x["goals"] != y["goals"]:
            kinds.add("goals after a failed command")
    if any(ref[k] != new[k] for k in ref if k not in ("steps", "hovers", "hoverDocs")):
        return None
    return " + ".join(sorted(kinds))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", action="append", required=True, help="name=GAME_WORKSPACE")
    ap.add_argument("--keywords", required=True)
    ap.add_argument("--fixtures", default="")
    ap.add_argument("--game-id", default="")
    ap.add_argument("--commit", default="", help="the game's commit, which its fixtures must name")
    ap.add_argument("--kinds", default="")
    ap.add_argument("--imports", default="")
    ap.add_argument("--lean", default="lean")
    ap.add_argument("--arg", action="append", default=[])
    ap.add_argument("--jobs", type=int, default=12)
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    variants = [(n, Path(d).resolve()) for n, d in (v.split("=", 1) for v in a.variant)]
    if len(variants) != 2:
        sys.exit("two variants: the unpatched one first")
    paths = {n: subprocess.run(["lake", "env", "printenv", "LEAN_PATH"], cwd=d, check=True,
                               capture_output=True, text=True).stdout.strip() for n, d in variants}
    game = variants[0][1]
    keywords = set(a.keywords.split(","))
    # as diff_check.py loads them
    if a.kinds:
        for line in Path(a.kinds).read_text().splitlines():
            cols = line.split("\t")
            diff_check.KINDS[cols[0]] = cols[1]
            if len(cols) > 5:
                diff_check.MODULE_OF[cols[0]] = cols[5]
    if a.imports:
        for line in Path(a.imports).read_text().splitlines():
            mod, _, imps = line.partition("\t")
            diff_check.IMPORTS[mod] = imps.split()
    fixtures = {}
    if a.fixtures:
        entry = json.loads(Path(a.fixtures).read_text())["games"].get(a.game_id.lower())
        if entry:
            if entry["commit"] != a.commit:
                sys.exit(f"fixtures are for commit {entry['commit']}, the game is at {a.commit or '?'}")
            fixtures = entry["levels"]

    levels = levels_of(game)
    first = {}
    for w, l in levels:
        first.setdefault(w, l)
    cases = {}
    for world, level in levels:
        meta = level_meta(game, world, level)
        for case, steps in cases_for(game, world, level, first_in_world=first[world] == level,
                                     fixture=(fixtures.get(f"{world}/{level}") or {}).get("steps")).items():
            cases.setdefault((world, level, tuple(steps)), case)
        if meta["module"] == "[anonymous]":
            continue
        src = (game / (meta["module"].replace(".", "/") + ".lean")).read_text()
        steps = reference_solution(src, meta["statementName"]) or []
        for k, step in enumerate(steps):
            kw = head(step)
            if kw not in keywords:
                continue
            extra = {"alone": [step], "twice": steps[:k + 1] + [step]}
            u = unknown(step, kw)
            if u:
                extra["unknown"] = steps[:k] + [u]
            for name, cmds in extra.items():
                cases.setdefault((world, level, tuple(cmds)), f"{kw}-{name}-{k}")
    inventories = {(w, l): level_inventory(level_meta(game, w, l)) for w, l in levels}

    def run(job):
        (world, level, cmds), (name, d) = job
        case = cases[(world, level, cmds)]
        try:
            res, _, _ = run_check(d, world, level, list(cmds), mode="lean", lean=a.lean, lean_path=paths[name],
                                  src_path=str(d), cwd=str(d), args=a.arg, hovers=case == "hovers",
                                  difficulty=DIFFICULTY.get(case, 2), inventory=inventories[(world, level)])
            return job, res, normalize(res)
        except Exception as e:  # noqa: BLE001 - recorded, and fails the run
            return job, None, "ERROR " + str(e)[:300]

    jobs = [(c, v) for c in cases for v in variants]
    print(f"{len(levels)} levels, {len(cases)} cases, {len(jobs)} checks", flush=True)
    results = {}
    with ThreadPoolExecutor(a.jobs) as ex:
        for i, (job, res, out) in enumerate(ex.map(run, jobs), 1):
            results[(job[0], job[1][0])] = (res, out)
            if i % 500 == 0:
                print(f"  {i}/{len(jobs)}", flush=True)
    ref_name, new_name = variants[0][0], variants[1][0]
    same, lost, explained, diff, refs_open = 0, [], Counter(), [], []
    for c, case in cases.items():
        (rr, ro), (nr, no) = results[(c, ref_name)], results[(c, new_name)]
        entry = {"world": c[0], "level": c[1], "case": case, "commands": list(c[2])}
        if case == "ref" and not ((rr or {}).get("completed") and (nr or {}).get("completed")):
            refs_open.append(entry)
        if ro == no and not str(ro).startswith("ERROR"):
            same += 1
        elif rr is not None and nr is not None and lost_error(rr, nr):
            lost.append(entry | {"patched": [d for d in diags(nr) if d.get("severity") == 1]})
        elif not str(ro).startswith("ERROR") and not str(no).startswith("ERROR") \
                and (why := explain(json.loads(ro), json.loads(no))):
            explained[why] += 1
        else:
            diff.append(entry | {ref_name: ro if isinstance(ro, str) else rr,
                                 new_name: no if isinstance(no, str) else nr})
    # the errors the unpatched build lost, by the name they concern (for review)
    lost_by = Counter(re.sub(r"`[^`]*`", lambda m: "`zzz`" if m.group(0) == "`zzz`" else "`<name>`",
                             e["patched"][0]["message"]) for e in lost)
    summary = {"levels": len(levels), "cases": len(cases), "same": same, "lost_errors": lost,
               "lost_errors_by_message": dict(lost_by), "explained": dict(explained),
               "differences": diff, "references_not_completed": refs_open}
    if a.out:
        Path(a.out).write_text(json.dumps(summary, indent=1, ensure_ascii=False))
    print(f"same {same}, lost errors (review) {len(lost)} {dict(lost_by)}, explained {dict(explained)}, "
          f"unexplained differences {len(diff)}, references not completed {len(refs_open)}")
    for e in lost:
        print("  lost:", e["world"], e["level"], e["case"], repr(e["commands"][-1][:50]), "->",
              [d.get("message", "")[:50] for d in e["patched"]][:2])
    for e in diff[:30]:
        print("  UNEXPLAINED:", e["world"], e["level"], e["case"], repr(e["commands"][-1][:60]))
    for e in refs_open[:10]:
        print("  REF NOT COMPLETED:", e["world"], e["level"])
    sys.exit(1 if diff or refs_open else 0)


if __name__ == "__main__":
    main()
