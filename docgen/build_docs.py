#!/usr/bin/env python3
"""The offline Mathlib documentation: doc-gen4's pages for what the games link to.

GameServer links an inventory item from Mathlib, Lean or Batteries to the online documentation
(https://leanprover-community.github.io/mathlib4_docs/find/?pattern=NAME#doc, or
.../tactics.html#userName-TACTIC for a tactic), and game texts may link to its pages. This
collects every such link of the games, finds the modules of their declarations and tactics
(docgen/modules.lean, with Mathlib's environment), documents exactly these modules with doc-gen4
(`single`, or `genCore` for Lean's own modules) and renders them (`fromDb`). The pages link to
the rest of the documentation, which is not included; the app shows a page that says so.

The result must not load anything from the network: MathJax comes from its npm package (the
parts its loader may load, in their places) and JuliaMono from lean4game's sources; the
polyfill is dropped, and Lato falls back to the system's sans-serif font. Then every link of
every game must reach its target, except the declarations in EXCLUDED.

  docgen/build_docs.py --content CONTENT_TREE... --doc-gen4 EXE --lean-path LEAN_PATH \\
      --source ROOT=URL... --mathjax mathjax-3.2.2.tgz --font JuliaMono-Regular.ttf \\
      --work DIR --out DIR

CONTENT_TREE: a game tree of content/pack_game.py, or several merged (games/OWNER/REPO/...).
LEAN_PATH: Mathlib's and its packages' `.lake/build/lib/lean` (Lean's own modules come with
`lean`, which must be the toolchain the libraries were built with). --source ROOT=URL: the
source of a library's modules, e.g. Mathlib=https://github.com/leanprover-community/mathlib4/blob/REV
(Lean's own modules link to Lean's sources at the toolchain's commit).
"""
import argparse, concurrent.futures, html, json, os, re, shutil, subprocess, sys, tarfile
from pathlib import Path
from urllib.parse import unquote

HERE = Path(__file__).resolve().parent
ONLINE = "https://leanprover-community.github.io/mathlib4_docs/"
LINK = re.compile(re.escape(ONLINE) + r"""[^\s)"'<>\]\\]*|https://leanprover-community\.github\.io/mathlib4_docs(?=[\s)"'<>\]\\]|$)""")
CORE_ROOTS = ("Init", "Std", "Lean", "Lake")
# Declarations doc-gen4 does not document, with the reason. A link to one of them shows the
# app's page for what is not in the offline documentation (as the online documentation, which
# lacks them too, shows its 404 page).
EXCLUDED = {
    "Bool.noConfusion": "doc-gen4 leaves out the noConfusion declarations Lean generates",
    "List.cons.injEq": "doc-gen4 leaves out this constructor injectivity theorem Lean generates; its statement is available in the game's inventory",
}
MATHJAX_CDN = '<script defer="true" src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-mml-chtml.js"></script>'
POLYFILL = '<script defer="true" src="https://cdnjs.cloudflare.com/polyfill/v3/polyfill.min.js?features=es6"></script>'
FONT_IMPORTS = [
    "@import url('https://cdnjs.cloudflare.com/ajax/libs/lato-font/3.0.0/css/lato-font.min.css');",
    "@import url('https://cdnjs.cloudflare.com/ajax/libs/juliamono/0.051/juliamono.css');",
]
JULIAMONO = """
/* JuliaMono from the app (lean4game's copy), instead of a font service */
@font-face {
    font-family: 'JuliaMono';
    src: url('fonts/JuliaMono-Regular.ttf') format('truetype');
    font-weight: normal;
    font-style: normal;
    font-display: block; /* local: no flash of the fallback font, which lacks many symbols */
}
"""
# MathJax's combined component and what its loader may load next to it (TeX extensions on
# demand, CHTML fonts, the menu's accessibility parts and speech rule engine)
MATHJAX_PARTS = ["tex-mml-chtml.js", "input/", "output/chtml/", "output/chtml.js", "a11y/", "sre/", "ui/",
                 "adaptors/"]


def strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, list):
        for v in x:
            yield from strings(v)
    elif isinstance(x, dict):
        for v in x.values():
            yield from strings(v)


def collect(trees):
    """{link: [where]} for every link to the online documentation in the games' data and
    translations"""
    links = {}
    games = sorted(g for t in trees for g in Path(t).glob("games/*/*") if (g / ".lake/gamedata").is_dir())
    if not games:
        sys.exit("no games in " + " ".join(map(str, trees)))
    for g in games:
        files = sorted((g / ".lake/gamedata").glob("*.json")) + sorted(g.glob(".i18n/*/Game.json"))
        for f in files:
            for s in strings(json.loads(f.read_text())):
                for u in LINK.findall(s):
                    u = u.rstrip(".,;:!?")  # the end of a sentence
                    links.setdefault(u, set()).add(f"{g.parent.name}/{g.name}")
    return {u: sorted(w) for u, w in sorted(links.items())}, len(games)


def target(url):
    """What a link shows: ("decl", NAME), ("tactic", NAME), ("page", PATH, ANCHOR) or ("root",)"""
    rest = url[len(ONLINE):] if url.startswith(ONLINE) else ""
    path, _, frag = rest.partition("#")
    path, _, query = path.partition("?")
    if path in ("", "index.html") and not query:
        return ("root",)
    if path in ("find", "find/", "find/index.html"):
        m = re.fullmatch(r"pattern=([^&]+)", query)
        if m and frag in ("doc", ""):
            return ("decl", unquote(m.group(1)))
        if not query and frag.startswith("doc/"):
            return ("decl", unquote(frag[4:]))
    if path == "tactics.html" and frag.startswith("userName-") and not query:
        return ("tactic", unquote(frag[len("userName-"):]))
    if path.endswith(".html") and not query and re.fullmatch(r"[A-Za-z0-9_/]+\.html", path):
        return ("page", path, unquote(frag))
    sys.exit(f"a link of an unknown form: {url}")


def run(cmd, log, env=None, cwd=None):
    with open(log, "w") as f:
        r = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, env=env, cwd=cwd)
    if r.returncode != 0:
        sys.stdout.write(Path(log).read_text()[-3000:])
        sys.exit(f"failed ({r.returncode}): {' '.join(map(str, cmd))}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--content", action="append", required=True)
    ap.add_argument("--doc-gen4", required=True)
    ap.add_argument("--lean-path", required=True)
    ap.add_argument("--source", action="append", default=[], help="ROOT=URL")
    ap.add_argument("--mathjax", required=True)
    ap.add_argument("--font", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--jobs", type=int, default=os.cpu_count())
    a = ap.parse_args()
    work, out = Path(a.work).resolve(), Path(a.out).resolve()
    shutil.rmtree(work, ignore_errors=True)
    (work / "logs").mkdir(parents=True)
    env = dict(os.environ, LEAN_PATH=a.lean_path)
    sources = dict(s.split("=", 1) for s in a.source)
    doc_gen4 = str(Path(a.doc_gen4).resolve())

    # 1. the links and what they show
    links, ngames = collect(a.content)
    targets = {u: target(u) for u in links}
    requests = sorted({f"{t[0]} {t[1]}" for t in targets.values() if t[0] in ("decl", "tactic")} |
                      {"module " + t[1][:-5].replace("/", ".") for t in targets.values() if t[0] == "page"})
    print(f"{len(links)} links in {ngames} games: "
          + ", ".join(f"{sum(t[0] == k for t in targets.values())} {k}" for k in ("decl", "tactic", "page", "root")))

    # 2. their modules
    (work / "requests.txt").write_text("\n".join(requests) + "\n")
    run(["lean", "--run", str(HERE / "modules.lean"), str(work / "requests.txt"), str(work / "answers.txt")],
        work / "logs/modules.txt", env=env)
    answers = {}
    for line in (work / "answers.txt").read_text().splitlines():
        kind, name, *mods = line.split(" ")
        answers[(kind, name)] = mods
    modules, unknown = set(), []
    for kind, name in (r.split(" ", 1) for r in requests):
        mods = answers.get((kind, name), [])
        if kind == "decl" and mods != ["?"]:
            modules.update(mods)
        elif kind == "tactic" and mods:
            modules.update(mods)
        elif kind == "module" and mods == ["yes"]:
            modules.add(name)
        else:
            unknown.append(f"{kind} {name}")
    if unknown:
        sys.exit("not in Mathlib's environment: " + ", ".join(unknown))
    modules = sorted(modules)
    print(f"{len(modules)} modules")

    # 3. doc-gen4: each module into the database, then the pages
    build = work / "build"
    build.mkdir()

    def document(m):
        log = work / "logs" / f"{m}.txt"
        root = m.split(".")[0]
        if root in CORE_ROOTS:
            cmd = [doc_gen4, "genCore", "-b", str(build), m, "api-docs.db"]
        elif root in sources:
            cmd = [doc_gen4, "single", "-b", str(build), m, "api-docs.db",
                   f"{sources[root]}/{m.replace('.', '/')}.lean"]
        else:
            sys.exit(f"{m}: no --source for {root}")
        run(cmd, log, env=env, cwd=work)

    # The first alone: doc-gen4 creates the database's tables atomically, but then reads
    # schema_meta and inserts the schema's hashes outside a transaction, so two processes on a new
    # database can both insert them, and one fails ("UNIQUE constraint failed: schema_meta.key").
    document(modules[0])
    with concurrent.futures.ThreadPoolExecutor(a.jobs) as pool:
        list(pool.map(document, modules[1:]))
    run([doc_gen4, "fromDb", "-b", str(build), str(build / "api-docs.db")], work / "logs/fromDb.txt", env=env, cwd=work)

    # 4. the pages, without network resources
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(build / "doc", out)
    replaced = 0
    for page in out.rglob("*.html"):
        s = page.read_text()
        if MATHJAX_CDN in s or POLYFILL in s:
            m = re.search(r'const SITE_ROOT="([^"]*)"', s)
            if not m:
                sys.exit(f"{page}: no SITE_ROOT")
            s = s.replace(POLYFILL, "").replace(
                MATHJAX_CDN, f'<script defer="true" src="{m.group(1)}mathjax/es5/tex-mml-chtml.js"></script>')
            page.write_text(s)
            replaced += 1
    css = out / "style.css"
    s = css.read_text()
    for imp in FONT_IMPORTS:
        if imp not in s:
            sys.exit(f"style.css: no {imp}")
        s = s.replace(imp, "")
    css.write_text(JULIAMONO + s)
    (out / "fonts").mkdir()
    shutil.copy(a.font, out / "fonts/JuliaMono-Regular.ttf")
    with tarfile.open(a.mathjax) as t:
        for m in t.getmembers():
            rel = m.name.removeprefix("package/es5/")
            if m.isfile() and m.name.startswith("package/es5/") and any(
                    rel == p or (p.endswith("/") and rel.startswith(p)) for p in MATHJAX_PARTS):
                dest = out / "mathjax/es5" / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(t.extractfile(m).read())
        lic = t.extractfile("package/LICENSE").read()
    (out / "mathjax/LICENSE").write_bytes(lic)
    print(f"MathJax and fonts local in {replaced} pages")

    # 5. checks: nothing from the network, and every link reaches its target
    external = []
    for f in out.rglob("*"):
        if f.suffix in (".html", ".css"):
            s = f.read_text()
            external += [f"{f.relative_to(out)}: {x}" for x in
                         re.findall(r'<(?:script|img|iframe)\b[^>]*\bsrc="(?:https?:)?//[^"]*"', s)
                         + re.findall(r'<link\b[^>]*\bhref="(?:https?:)?//[^"]*"', s)
                         + re.findall(r'@import[^;]*|url\(\s*[\'"]?(?:https?:)?//[^)]*\)', s)]
    if external:
        sys.exit("resources from the network:\n" + "\n".join(external[:20]))

    data = json.loads((out / "declarations/declaration-data.bmp").read_text())
    decls = data["declarations"]
    tactics_page = (out / "tactics.html").read_text()
    report, missing, excluded = {}, [], []

    def has_anchor(page, anchor):
        return page.is_file() and (not anchor or f'id="{html.escape(anchor)}"' in page.read_text())

    for url, t in targets.items():
        if t[0] == "decl":
            d = decls.get(t[1])
            page, _, anchor = (d or {}).get("docLink", "").removeprefix("./").partition("#")
            ok = d is not None and has_anchor(out / page, anchor)
            where = d and d["docLink"]
        elif t[0] == "tactic":
            ok = f'id="userName-{html.escape(t[1])}"' in tactics_page
            where = f"tactics.html#userName-{t[1]}"
        elif t[0] == "page":
            ok = has_anchor(out / t[1], t[2])
            where = t[1] + (f"#{t[2]}" if t[2] else "")
        else:
            ok, where = (out / "index.html").is_file(), "index.html"
        if t[0] == "decl" and t[1] in EXCLUDED:
            if ok:
                sys.exit(f"{t[1]} is documented: remove it from EXCLUDED")
            excluded.append(t[1])
            where = None
        elif not ok:
            missing.append(f"{url} ({', '.join(links[url])})")
        report[url] = {"target": list(t), "at": where, "games": links[url]}
    if missing:
        sys.exit("links without their target:\n" + "\n".join(missing))
    (out / "offline-docs.json").write_text(json.dumps(
        {"modules": modules, "links": report, "excluded": {n: EXCLUDED[n] for n in sorted(set(excluded))}},
        indent=1, ensure_ascii=False) + "\n")
    files = [f for f in out.rglob("*") if f.is_file()]
    print(f"{len(links)} links reach their target ({len(set(excluded))} excluded); "
          f"{len(files)} files, {sum(f.stat().st_size for f in files) // 1000} kB")


if __name__ == "__main__":
    main()
