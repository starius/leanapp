#!/usr/bin/env python3
"""Checks that every level's inventory offers the theorems the level tells the player to use:
those its reference solution names, and those in the code of its introduction and hints
(`…`). A theorem is missing when the game's inventory does not have it, or has it locked
(introduced by a later level) or disabled at the level. The game server rejects such a theorem
when the player writes it, unless it is written with field notation (`X.symm`), which it does not
check; either way the player cannot find it in the inventory.

  inventory_audit.py --assets ASSETS_CONTENT_DIR --inst SCRATCH_DIR --lean LEAN
                     [--game owner/repo ...] [--exceptions inventory_exceptions.json]

The games are installed as the app does (install_emulate.py); inventory_audit.lean runs in each
game's environment and resolves the names in each level's scope. Findings that were reviewed
and are fine (a tactic mentioned in a text, a theorem the level itself proves, the goal of a
later level) are listed with the reason in inventory_exceptions.json. Exits 1 on a finding not
listed there, or on a listed one that no longer occurs.
"""
import argparse, json, os, re, subprocess, sys, tempfile
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
from diff_check import reference_solution  # noqa: E402

# Lean identifiers (letters as Lean's isLetterLike, subscripts as isSubScriptAlnum), dotted
START = "A-Za-z_Ͱ-κμ-Ͽἀ-῾℀-⅏"
REST = START + "0-9'!?₀-ₜᵢ-ᵪ"
IDENT = re.compile(f"(?<![{REST}.])[{START}][{REST}]*(?:\\.[{START}][{REST}]*)*")
CODE = re.compile(r"(`+)(.+?)\1", re.S)
HINT = re.compile(r'\bHint\s*(?:\([^)]*\)\s*)*"((?:[^"\\]|\\.)*)"', re.S)
# names a proof binds itself: `have h`, `intro a b`, `fun x ↦`, `cases h with a b`, ... (up to the
# end of the binder: `:`, `:=`, `↦`, `=>`, `;`, `|`, the line's end)
BINDERS = re.compile(r"\b(?:have|let|set|obtain|by_cases|by_contra|intro|intros|rintro|rename_i|with|"
                     r"fun|λ)\s+([^:=↦;|\n]*)")


def names(text):
    """the names `text` uses: an identifier counts unless it is in a binder, or comes after the
    first binder of that name (then it is the local, in the usual case)"""
    bound_at, binder_spans = {}, []
    for m in BINDERS.finditer(text):
        binder_spans.append(m.span(1))
        for b in IDENT.finditer(m.group(1)):
            bound_at.setdefault(b.group(0), m.start(1) + b.start())
    used = set()
    for m in IDENT.finditer(text):
        if any(lo <= m.start() < hi for lo, hi in binder_spans):
            continue
        if m.start() < bound_at.get(m.group(0), len(text)):
            used.add(m.group(0))
    return used


def uncommented(source):
    """the source without its comments (a commented-out hint is not shown)"""
    source = re.sub(r"/-[\s\S]*?-/", "", source)
    return "\n".join(line for line in source.split("\n") if not line.lstrip().startswith("--"))


def candidates(game_dir):
    """{world: {level: [names]}}: the names of each level's reference solution and texts' code"""
    out = {}
    for f in sorted((game_dir / ".lake" / "gamedata").glob("level__*__*.json")):
        world, level = re.fullmatch(r"level__(.+)__(\d+)\.json", f.name).groups()
        meta = json.loads(f.read_text())
        if meta.get("module") in (None, "[anonymous]"):
            continue
        src = (game_dir / (meta["module"].replace(".", "/") + ".lean")).read_text()
        proof = reference_solution(src, meta.get("statementName") or "[anonymous]") or []
        texts = [meta.get("introduction") or ""] + HINT.findall(uncommented(src))
        code = [m.group(2) for t in texts for m in CODE.finditer(t)]
        out.setdefault(world, {})[level] = sorted(names("\n".join(proof)) | names("\n".join(code)))
    return out


def audit(gid, lean_path, game_dir, lean, options):
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "in.json").write_text(json.dumps(candidates(game_dir)))
        (tmp / "Audit.lean").write_text("import Game\n" + (TOOLS / "inventory_audit.lean").read_text())
        r = subprocess.run([lean, *options, str(tmp / "Audit.lean")], cwd=game_dir, text=True, capture_output=True,
                           env=dict(os.environ, LEAN_PATH=lean_path, AUDIT_IN=str(tmp / "in.json"),
                                    AUDIT_OUT=str(tmp / "out.json")))
        if r.returncode != 0 or not (tmp / "out.json").exists():
            sys.exit(f"{gid}: inventory_audit.lean failed:\n{r.stdout}{r.stderr}")
        return json.loads((tmp / "out.json").read_text())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--assets", required=True)
    ap.add_argument("--inst", required=True)
    ap.add_argument("--lean", required=True)
    ap.add_argument("--game", action="append", default=[])
    ap.add_argument("--exceptions", default=str(TOOLS / "inventory_exceptions.json"))
    a = ap.parse_args()
    index = json.loads((Path(a.assets) / "index.json").read_text())
    games = {f"{g['owner']}/{g['repo']}".lower(): g for g in index["games"]}
    wanted = [g.lower() for g in a.game] or sorted(games)
    exceptions = {gid.lower(): v for gid, v in json.loads(Path(a.exceptions).read_text())["games"].items()}
    bad = 0
    for gid in wanted:
        line = subprocess.run([sys.executable, str(TOOLS / "install_emulate.py"), "--assets", a.assets, "--dest", a.inst,
                               "--game", gid], text=True, capture_output=True, check=True).stdout.strip().split("\n")[-1]
        _, lean_path, game_dir = line.split(" ")
        options = [f"-D{k}={str(v).lower() if isinstance(v, bool) else v}"
                   for k, v in games[gid].get("options", {}).items()]
        found = audit(gid, lean_path, Path(game_dir), a.lean, options)
        known = exceptions.get(gid, {})
        seen, listed = set(), 0
        for f in found:
            key = f"{f['level']} {f['written']}"
            seen.add(key)
            if key in known:
                listed += 1
            else:
                bad += 1
                print(f"FAIL {gid} {f['level']}: `{f['written']}` names {f['theorem']}, {f['status']} at the level")
        for key in sorted(set(known) - seen):
            bad += 1
            print(f"FAIL {gid}: the exception {key!r} no longer occurs; remove it from {a.exceptions}")
        print(f"{gid}: {len(found)} findings, {listed} of them listed as fine", flush=True)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
