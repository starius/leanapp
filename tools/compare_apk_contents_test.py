#!/usr/bin/env python3
"""Tests of nix/compare-apk-contents.py on small archives: the same files, v1 signature files
added, another file added, a file changed, its compression changed, a file named twice.

  tools/compare_apk_contents_test.py
"""
import subprocess, sys, tempfile, warnings, zipfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "nix" / "compare-apk-contents.py"
BASE = [("AndroidManifest.xml", b"manifest", zipfile.ZIP_DEFLATED),
        ("classes.dex", b"dex", zipfile.ZIP_STORED)]


def apk(path, entries):
    with warnings.catch_warnings():  # "Duplicate name"
        warnings.simplefilter("ignore")
        with zipfile.ZipFile(path, "w") as z:
            for name, data, how in entries:
                z.writestr(zipfile.ZipInfo(name), data, compress_type=how)
    return path


def compare(d, signed):
    unsigned = apk(d / "unsigned.apk", BASE)
    r = subprocess.run([sys.executable, SCRIPT, apk(d / "signed.apk", signed), unsigned],
                       capture_output=True, text=True)
    return r.returncode, r.stdout


def main():
    v1 = [("META-INF/MANIFEST.MF", b"m", zipfile.ZIP_DEFLATED),
          ("META-INF/KEY.SF", b"s", zipfile.ZIP_DEFLATED),
          ("META-INF/KEY.RSA", b"r", zipfile.ZIP_DEFLATED)]
    cases = [
        ("same files", BASE, 0, ""),
        ("v1 signature files added", BASE + v1, 0, ""),
        ("another file added", BASE + [("assets/x", b"x", zipfile.ZIP_STORED)], 1, "added: assets/x"),
        ("a file changed", [BASE[0], ("classes.dex", b"DEX", zipfile.ZIP_STORED)], 1, "differs: classes.dex"),
        ("compression changed", [BASE[0], ("classes.dex", b"dex", zipfile.ZIP_DEFLATED)], 1,
         "differs: classes.dex"),
        ("a file missing", BASE[:1], 1, "missing: classes.dex"),
        ("a file named twice", BASE + [("classes.dex", b"other", zipfile.ZIP_STORED)], 1,
         "named twice in"),
    ]
    failed = []
    with tempfile.TemporaryDirectory() as t:
        for name, signed, want_rc, want_out in cases:
            rc, out = compare(Path(t), signed)
            ok = rc == want_rc and want_out in out
            print("ok  " if ok else "FAIL", name, rc, out.strip().splitlines()[0] if out.strip() else "")
            if not ok:
                failed.append(name)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
