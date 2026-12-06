#!/usr/bin/env python3
"""Differential proof-check test: run the same `Game.checkProof` cases against several library
trees (e.g. the stock one and a slimmed one) and report every difference.

For each level of the game it checks:
  ref      the level's reference solution (from the `Statement` block, hints and branches removed)
  hovers   the same with hover information (types and docstrings of identifiers) requested
  half     the first half of the reference solution's steps (unsolved goals, hints)
  wrong    `exact foo` (unknown identifier)
  simp, decide, omega, rfl, trivial   single tactics (inventory restrictions, core automation)
  thm-*    inventory probes (below): the game server checks library theorems against the level's
           inventory, but only constants that are theorems in the environment
With --fixtures, a level listed there for the game (--game-id) gets the fixture's solution as
`ref` (and `hovers`, `half`), and its upstream reference as `ref-upstream`, which is compared
but need not complete. Fixtures name the game's commit (--commit) and each level's statement
(name and hash); a mismatch fails the run.

  diff_check.py --game DIR --lean LEAN --variant stock=P1:P2 --variant slim=Q1:Q2
                [--arg -Dk=v ...] [--jobs 12] [--levels World/N,...] [--out results.json]
                [--shared NAME=Q1:Q2] [--lean-for NAME=LEAN ...] [--shared-jobs N]

Inventory probes, in every level (`have := @T`): a core theorem (`Nat.le_refl`), a Mathlib
theorem (`le_refl`), the first locked and the first disabled theorem of the level (with --kinds,
the first that is a theorem in the stock environment, as the game server checks only theorems;
with --imports also, the first that exists at the level: a game theorem that a later level
states does not). On the first level of every world also: the core probe at difficulty 1
(warnings instead of errors), and the ENV_PROBES (`unfold`, `rw`, `simp` with library
definitions, `decide`, `native_decide`).

Checks send the inventory of a player who completed the levels before this one: the client
sends the items its player has unlocked (the new items of every completed level), which are the
level's unlocked items. The game server reads it only for names that are not a tactic of the
level (a definition such as `Prop` written as a term) and for locked items.

Results are compared as canonical JSON (`normalize`), with each step's diagnostics in a fixed
order. The first variant is the reference. Fails closed: exits 1 if
  * a case differs between the variants. A differing case is also run again on each variant,
    one check at a time, and the entry records whether the difference reproduces; it fails
    either way;
  * a check raises (server crash, RPC error, timeout) in any variant;
  * a level's reference solution cannot be extracted or does not complete in the reference
    variant, or a level has no `Statement` (nothing to check, `no_statement`);
  * an inventory probe does not get its inventory message in the reference variant although
    the theorem exists and the level does not allow it (`probe_failures`; `probes` counts per
    probe how often the message came, the theorem was allowed, or it does not exist there).
"""
import argparse, hashlib, json, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_level import SharedSession, document_for, run_check  # noqa: E402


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


def mask_strings(text):
    """`text` with string literals, quotes included, blanked (newlines kept), so that a hint is
    never taken for code (a hint's quote may stand alone at the start of a line)."""
    out, i = [], 0
    while i < len(text):
        if text[i] == '"':
            j = strip_string(text, i)
            out.append(re.sub(r"[^\n]", " ", text[i:j]))
            i = j
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


STATEMENT = re.compile(r"^(?:@\[[^\]\n]*\][ \t]*)?Statement\b(.*?):=\s*by[ \t]*(?:\n|(?=\{))", re.S | re.M)


def select_statement(source, name="[anonymous]"):
    """(comment-free source, match of the level's `Statement ... := by`) or None. A file may
    have several `Statement`s: the level's is the one named `name` (the level's `statementName`,
    possibly with a namespace), for `[anonymous]` the last unnamed one, otherwise the last one."""
    src = strip_comments(source)
    found = list(STATEMENT.finditer(mask_strings(src)))
    if not found:
        return None

    def ident(m):
        i = re.match(r"[^\s({\[⦃:]+", m.group(1).lstrip())
        return i.group(0) if i else ""
    named = [m for m in found if ident(m) and (name == ident(m) or name.endswith("." + ident(m)))]
    unnamed = [m for m in found if not ident(m)]
    return src, (named or (unnamed if name == "[anonymous]" else []) or found)[-1]


def statement_sha256(source, name="[anonymous]"):
    """Hash of the level's `Statement ... := by` text (whitespace normalized)."""
    sel = select_statement(source, name)
    text = " ".join(sel[0][sel[1].start():sel[1].end()].split()) if sel else ""
    return hashlib.sha256(text.encode()).hexdigest()


def reference_solution(source, name="[anonymous]"):
    """Tactic lines of the level's `Statement ... := by` proof (see select_statement), without
    comments, `Hint` and `Branch`."""
    sel = select_statement(source, name)
    if not sel:
        return None
    src, m = sel
    body = src[m.end():]
    masked = mask_strings(body)
    if masked.lstrip().startswith("{"):  # `by { ... }`: the proof is the block
        start = len(masked) - len(masked.lstrip()) + 1
        depth, end = 0, len(masked)
        for i in range(start - 1, len(masked)):
            depth += {"{": 1, "}": -1}.get(masked[i], 0)
            if depth == 0:
                end = i
                break
        text = body[start:end]
    else:
        end = pos = 0
        for line in masked.split("\n"):
            # the proof ends at the next command, which may be indented too (strings blanked:
            # a hint's line may start with "theorem")
            if line.strip() and (not line.startswith(" ") or COMMAND.match(line.strip())):
                break
            pos += len(line) + 1
            end = pos
        text = body[:end]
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


# library declarations whose bodies the v0.2-v0.3 reduced environment did not have (see
# content/slim_oleans.lean): `unfold`/`rw`/`simp` need them, `decide`/`native_decide` evaluate
ENV_PROBES = {
    "unfold": "have h : Nat.gcd 0 5 = 5 := by unfold Nat.gcd; rfl",
    "rw-def": "have h : Nat.gcd 0 5 = 5 := by rw [Nat.gcd]; rfl",
    "simp-def": "have h : Array.appendList #[1] [2] = #[1, 2] := by simp only [Array.appendList]; rfl",
    "decide-def": "have h : #[1, 2].all (· > 0) = true := by decide",
    "native": "have h : #[1, 2].all (· > 0) = true := by native_decide",
}
DIFFICULTY = {"thm-core-d1": 1}  # other cases: 2 (errors for unavailable items)
INVENTORY_MESSAGES = {"available": "is not available in this game", "locked": "You have not unlocked the",
                      "disabled": "is disabled in this level"}


def level_meta(game, world, level):
    return json.loads((game / ".lake" / "gamedata" / f"level__{world}__{level}.json").read_text())


KINDS = {}  # declaration -> kind in the stock environment (--kinds)
MODULE_OF = {}  # declaration -> its module (--kinds, with --imports)
IMPORTS = {}  # module -> its direct imports (--imports)
_CLOSURE = {}


def imported(module):
    """The modules `module` imports, directly or not."""
    if module not in _CLOSURE:
        seen, todo = set(), list(IMPORTS.get(module, []))
        while todo:
            m = todo.pop()
            if m not in seen:
                seen.add(m)
                todo.extend(IMPORTS.get(m, []))
        _CLOSURE[module] = seen
    return _CLOSURE[module]


def exists_at(meta, name):
    """Whether the declaration exists when the level is checked: it is in a module that the
    level's module imports. None without --imports, or for a declaration of the level's module
    itself (it depends on where in the file)."""
    if not IMPORTS:
        return None
    module = MODULE_OF.get(name)
    if module is None:
        return False
    if module == meta["module"]:
        return None
    return module in imported(meta["module"])


def level_inventory(meta):
    """What the client sends for a player who completed the levels before this one."""
    return sorted({t["name"] for k in ("tactics", "theorems", "definitions")
                   for t in meta.get(k) or [] if not t.get("locked")})


def inventory_probes(meta):
    """case -> (theorem, the term the probe writes for it, the messages one of which the game
    server must report for it on stock)."""
    tiles = [t for t in meta.get("theorems") or [] if not t.get("hidden")
             and (not KINDS or KINDS.get(t["name"]) == "theorem")
             and (not IMPORTS or exists_at(meta, t["name"]))]
    probes = {"thm-core": ("Nat.le_refl", "@Nat.le_refl", ["available", "locked", "disabled"]),
              "thm-mathlib": ("le_refl", "@_root_.le_refl", ["available", "locked", "disabled"])}
    locked = [t["name"] for t in tiles if t.get("locked") and not t.get("disabled")]
    disabled = [t["name"] for t in tiles if t.get("disabled")]
    if locked:
        probes["thm-locked"] = (locked[0], f"@{locked[0]}", ["locked"])
    if disabled:
        probes["thm-disabled"] = (disabled[0], f"@{disabled[0]}", ["disabled"])
    return probes


def cases_for(game, world, level, first_in_world=False, fixture=None):
    meta = level_meta(game, world, level)
    if meta["module"] == "[anonymous]":  # no `Statement`: nothing to prove or check against
        return {}
    src = (game / (meta["module"].replace(".", "/") + ".lean")).read_text()
    ref = reference_solution(src, meta["statementName"])
    cases = {}
    if fixture:  # the upstream reference does not complete on stock (tools/level_fixtures.json)
        cases["ref-upstream"] = ref or []
        ref = fixture
    cases.update({"ref": ref or [], "hovers": ref or []})
    if ref and len(ref) > 1:
        cases["half"] = ref[: len(ref) // 2]
    cases["wrong"] = ["exact foo"]
    for t in ["simp", "decide", "omega", "rfl", "trivial"]:
        cases[t] = [t]
    # library theorems: the game server checks them against the level's inventory (only if they
    # are theorems in the environment)
    for case, (_, term, _) in inventory_probes(meta).items():
        cases[case] = [f"have := {term}"]
    if first_in_world:  # environment probes, independent of the level
        cases["thm-core-d1"] = ["have := @Nat.le_refl"]
        for case, tactic in ENV_PROBES.items():
            cases[case] = [tactic]
    return cases


def probe_status(meta, case, res):
    """For an inventory probe on stock: "exercised" (the game server reported its inventory
    message), "allowed" (the level allows the theorem), "absent" (no such constant at this
    level: Mathlib's `le_refl` in a game without Mathlib; from --imports, or without it from an
    unknown-identifier error), or a failure message. None for other cases."""
    probes = inventory_probes(meta)
    if case == "thm-core-d1":
        thm, _, kinds = probes["thm-core"]
    elif case in probes:
        thm, _, kinds = probes[case]
    else:
        return None
    msgs = [d.get("message", "") for st in (res or {}).get("steps", []) for d in st.get("diagnostics", [])]
    if any(f"'{thm}'" in m and any(INVENTORY_MESSAGES[k] in m for k in kinds) for m in msgs):
        return "exercised"
    allowed = {t["name"] for t in meta.get("theorems") or [] if not t.get("locked") and not t.get("disabled")}
    if case in ("thm-core", "thm-core-d1", "thm-mathlib") and thm in allowed:
        return "allowed"
    present = exists_at(meta, thm)
    if present is False:
        return "absent"
    short = thm.rpartition(".")[2]
    if present is None and any(m.startswith("Unknown") and short in m for m in msgs):
        return "absent"
    return f"no inventory message for {thm}: {msgs[:3]}"


def levels_of(game):
    out = []
    for f in sorted((game / ".lake" / "gamedata").glob("level__*__*.json")):
        _, world, level = f.stem.split("__")
        out.append((world, int(level)))
    return out


def normalize(res):
    """The result as canonical JSON, with two orders fixed that do not depend on the libraries:
    * A step's `diagnostics` are sorted (a multiset: repeated ones are kept). The language
      server collects a document's messages in the order in which their snapshot tasks finish
      (`reportSnapshots` in Lean's FileWorker): the game server's inventory message, logged by
      the `Runner` command, comes before or after the error of the tactic, which is elaborated
      in its own task. Under load either order occurs, on the same library tree too.
    * A hint's `varNames` (hint variable -> player variable) is sorted when its hint variables
      are distinct: the game server lists it in the iteration order of a hash map keyed by
      Lean's internal variable ids, which depend on how many fresh names elaboration used
      before (e.g. fewer library declarations to try), and the client only looks names up in
      it. With a repeated name the order decides the lookup, so it is kept."""
    def walk(x):
        if isinstance(x, dict):
            vn = x.get("varNames")
            if isinstance(vn, list) and len({v[0] for v in vn}) == len(vn):
                x = dict(x, varNames=sorted(vn))
            x = {k: walk(v) for k, v in x.items()}
            if isinstance(x.get("diagnostics"), list) and "tactic" in x:  # a step
                x["diagnostics"] = sorted(x["diagnostics"], key=lambda d: json.dumps(d, sort_keys=True))
            return x
        if isinstance(x, list):
            return [walk(v) for v in x]
        return x
    return json.dumps(walk(res), sort_keys=True, ensure_ascii=False)


def hygienic(out, game, meta):
    """`out` with the main module in Lean's generated (hygienic) names replaced, where it is the
    level's own module or the module of the document that checks it in the app (see
    check_level.document_for): `x._@.Game.Levels.W.L01.123._hygCtx._hyg.4`. The app checks a
    level in the document of another module with the same imports; nothing else of the result
    depends on it. The number of a context (`123`) is a hash of the command's text or of its
    declaration's name, and the Runner's `the_theorem` has a hygienic name with the module in it
    (`inst✝` of its statement: LinearAlgebra, VectorSpaceWorld 1), so the contexts are numbered
    in the order they first appear."""
    src_file = game / (meta["module"].replace(".", "/") + ".lean")
    _, doc = document_for(game, src_file.read_text(), src_file)
    for m in {meta["module"], str(doc.relative_to(game).with_suffix("")).replace("/", ".")}:
        out = re.sub(r"\._@\." + re.escape(m) + r"\.(?=(\d+\.)?_hyg)", "._@.<module>.", out)
    contexts = {}
    return re.sub(r"\._@\.<module>\.(\d+)\._hygCtx",
                  lambda x: f"._@.<module>.<ctx{contexts.setdefault(x[1], len(contexts))}>._hygCtx", out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--game", required=True)
    ap.add_argument("--lean", required=True)
    ap.add_argument("--variant", action="append", required=True, help="name=LEAN_PATH")
    ap.add_argument("--arg", action="append", default=[])
    ap.add_argument("--jobs", type=int, default=12)
    ap.add_argument("--levels", default="")
    ap.add_argument("--out", default="")
    ap.add_argument("--fixtures", default="", help="level_fixtures.json")
    ap.add_argument("--game-id", default="", help="owner/repo, to look the game up in --fixtures")
    ap.add_argument("--commit", default="", help="the game's commit, which its fixtures must name")
    ap.add_argument("--kinds", default="", help="check_env.lean's digest.txt of the stock environment")
    ap.add_argument("--imports", default="", help="check_env.lean's imports.txt (with --kinds)")
    ap.add_argument("--shared", default="", help="NAME=LEAN_PATH: also check as the app does, "
                    "levels with the same imports in one document (variants NAME and NAME-back)")
    ap.add_argument("--chunk", type=int, default=8, help="consecutive levels per shared session")
    ap.add_argument("--lean-for", action="append", default=[],
                    help="NAME=LEAN: the lean of variant NAME (or of the --shared variant) instead of --lean, "
                    "e.g. device_lean.py")
    ap.add_argument("--shared-jobs", type=int, default=0, help="shared sessions at a time (default --jobs)")
    a = ap.parse_args()
    if a.kinds:
        for line in Path(a.kinds).read_text().splitlines():
            cols = line.split("\t")
            KINDS[cols[0]] = cols[1]
            if len(cols) > 5:
                MODULE_OF[cols[0]] = cols[5]
    if a.imports:
        if not MODULE_OF:
            sys.exit("--imports needs --kinds with modules")
        for line in Path(a.imports).read_text().splitlines():
            mod, _, imps = line.partition("\t")
            IMPORTS[mod] = imps.split()
    fixtures = {}
    if a.fixtures:
        entry = json.loads(Path(a.fixtures).read_text())["games"].get(a.game_id.lower())
        if entry:
            if entry["commit"] != a.commit:
                sys.exit(f"fixtures are for commit {entry['commit']}, the game is at {a.commit or '?'}")
            fixtures = entry["levels"]
    game = Path(a.game).resolve()
    variants = [v.split("=", 1) for v in a.variant]
    if len(variants) < (1 if a.shared else 2) or len({n for n, _ in variants}) != len(variants):
        sys.exit("need at least two distinctly named variants, or one and --shared")
    lean_for = dict(x.split("=", 1) for x in a.lean_for)
    if set(lean_for) - {n for n, _ in variants} - {a.shared.split("=", 1)[0]}:
        sys.exit("--lean-for names an unknown variant")
    levels = levels_of(game)
    if a.levels:
        want = {tuple(x.split("/")) for x in a.levels.split(",")}
        levels = [(w, l) for w, l in levels if (w, str(l)) in want]
    if not levels:
        sys.exit("no levels selected")

    for key, fx in fixtures.items():  # fixtures must match the level they were written for
        w, _, l = key.rpartition("/")
        if (w, int(l)) not in levels_of(game):
            sys.exit(f"stale fixture {key}: no such level")
        meta = level_meta(game, w, int(l))
        src = (game / (meta["module"].replace(".", "/") + ".lean")).read_text()
        if (meta["statementName"], statement_sha256(src, meta["statementName"])) != \
                (fx["statementName"], fx["statement_sha256"]):
            sys.exit(f"stale fixture {key}: the level's statement changed")
    first = {}
    for world, level in levels:
        first.setdefault(world, level)
    cases = {(w, l): cases_for(game, w, l, first_in_world=first[w] == l,
                               fixture=(fixtures.get(f"{w}/{l}") or {}).get("steps")) for w, l in levels}
    inventories = {(w, l): level_inventory(level_meta(game, w, l)) for w, l in levels}
    jobs = []
    for world, level in levels:
        for case, steps in cases[(world, level)].items():
            for name, path in variants:
                jobs.append((world, level, case, steps, name, path))

    def run(job):
        world, level, case, steps, name, path = job
        t = time.time()
        try:
            res, _, _ = run_check(game, world, level, steps, mode="lean", lean=lean_for.get(name, a.lean),
                                  lean_path=path,
                                  src_path=str(game), cwd=str(game), args=a.arg,
                                  hovers=case == "hovers", difficulty=DIFFICULTY.get(case, 2),
                                  inventory=inventories[(world, level)])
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

    # As the app checks: consecutive levels in game order share one Lean server, in which levels
    # with the same imports share a document. Every case of every level of a chunk, forwards and
    # then backwards (variant NAME-back), so that each level is checked after other levels, with
    # the same or other imports, and again after coming back to it.
    shared = []
    if a.shared:
        sname, spath = a.shared.split("=", 1)
        shared = [sname, sname + "-back"]
        order = sorted(levels, key=lambda wl: (wl[0], wl[1]))
        chunks = [order[i:i + a.chunk] for i in range(0, len(order), a.chunk)]

        def run_chunk(chunk):
            out = {}
            sess = SharedSession(game, lean_for.get(sname, a.lean), spath, str(game), a.arg)
            try:
                for name, seq in [(sname, chunk), (sname + "-back", list(reversed(chunk)))]:
                    for world, level in seq:
                        for case, steps in cases[(world, level)].items():
                            t = time.time()
                            try:
                                res = sess.check(world, level, steps, difficulty=DIFFICULTY.get(case, 2),
                                                 hovers=case == "hovers", inventory=inventories[(world, level)])
                                o = normalize(res)
                            except Exception as e:  # noqa: BLE001 - recorded, and fails the run
                                res, o = None, "ERROR " + str(e)[:500]
                            out[(world, level, case, name)] = (res, o, time.time() - t)
            finally:
                sess.close()
            return out

        with ThreadPoolExecutor(a.shared_jobs or a.jobs) as ex:
            for i, out in enumerate(ex.map(run_chunk, chunks)):
                results.update(out)
                print(f"  shared: {i + 1}/{len(chunks)} chunks, {time.time() - t0:.0f}s", file=sys.stderr)

    bad = 0
    ref_name = variants[0][0]
    summary = {"levels": len(levels), "checks": len(jobs), "differences": [], "ref_failures": [],
               "errors": [], "no_statement": [], "probes": {}, "probe_failures": [],
               "fixtures": sorted(f"{w}/{l}" for w, l in levels if f"{w}/{l}" in fixtures), "seconds": {}}
    for (world, level, case, name), (_, out, _) in results.items():
        if out.startswith("ERROR "):
            summary["errors"].append({"level": f"{world}/{level}", "case": case, "variant": name,
                                      "error": out[6:300]})
    for world, level in levels:
        if not cases[(world, level)]:
            summary["no_statement"].append(f"{world}/{level}")
        meta = level_meta(game, world, level)
        for case in cases[(world, level)]:
            base = results[(world, level, case, ref_name)]
            if case == "ref" and not (base[0] or {}).get("completed"):
                summary["ref_failures"].append(f"{world}/{level}")  # also: nothing extracted
            st = probe_status(meta, case, base[0])
            if st in ("exercised", "allowed", "absent"):
                counts = summary["probes"].setdefault(case, {})
                counts[st] = counts.get(st, 0) + 1
            elif st:
                summary["probe_failures"].append({"level": f"{world}/{level}", "case": case, "why": st[:300]})
            for name, path in variants[1:] + [(n, None) for n in shared]:
                other = results[(world, level, case, name)]
                if other[1] == base[1]:
                    continue
                if path is None and hygienic(base[1], game, meta) == hygienic(other[1], game, meta):
                    continue
                # around the first divergence
                k = next((i for i, (x, y) in enumerate(zip(base[1], other[1])) if x != y),
                         min(len(base[1]), len(other[1])))
                entry = {"level": f"{world}/{level}", "case": case, "variant": name, "at": k,
                         ref_name: base[1][max(0, k - 300):k + 600], name: other[1][max(0, k - 300):k + 600]}
                # again, one check at a time, to tell whether it only appears under load; it fails
                # either way (not for the shared variants, whose result depends on the sequence)
                if path is not None:
                    again = {n: run((world, level, case, cases[(world, level)][case], n, pth))[1][1]
                             for n, pth in [(ref_name, variants[0][1]), (name, path)]}
                    entry["rerun"] = {"reproduced": again[ref_name] != again[name],
                                      "changed": [n for n, o in [(ref_name, base[1]), (name, other[1])]
                                                  if again[n] != o],
                                      "errors": [n for n, o in again.items() if o.startswith("ERROR ")]}
                bad += 1
                summary["differences"].append(entry)
    for name in [n for n, _ in variants] + shared:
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
    sys.exit(1 if bad or summary["ref_failures"] or summary["errors"] or summary["no_statement"]
             or summary["probe_failures"] else 0)


if __name__ == "__main__":
    main()
