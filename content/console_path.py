"""The Lean console's packages, shared by the APK (make_bundles.py) and the web bundle
(web/package.py), so that both consoles import the same libraries."""
import sys


def console_lean_path(tree):
    """core and every other package under tree/lean but the games' own (GameServer, i18n);
    a package in two revisions ends the build, as an import could resolve to either."""
    units = sorted(str(u.relative_to(tree)) for u in (tree / "lean").glob("*/*") if u.is_dir())
    by_name = {}
    for unit in units:
        name = unit.rsplit("/", 1)[1].split("@")[0]
        if name in ("GameServer", "i18n"):
            continue
        if name in by_name:
            sys.exit(f"two revisions of {name} for the console: {by_name[name]}, {unit}")
        by_name[name] = unit
    if "core" not in by_name:
        sys.exit("no core library for the console")
    return [by_name.pop("core")] + sorted(by_name.values())
