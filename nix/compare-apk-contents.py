#!/usr/bin/env python3
"""Check that a signed APK has the same files as an unsigned one: every entry of UNSIGNED with
the same name, contents and compression in SIGNED, and in SIGNED nothing else than the files of
a v1 (JAR) signature (META-INF/MANIFEST.MF, META-INF/*.SF, *.RSA, *.DSA, *.EC). Prints the
differences, and any file named twice in either archive; exit 1 if there are any.

  compare-apk-contents.py SIGNED UNSIGNED
"""
import re, sys, zipfile
from collections import Counter

V1 = re.compile(r"META-INF/(MANIFEST\.MF|[^/]+\.(SF|RSA|DSA|EC))")


def main():
    signed, unsigned = (zipfile.ZipFile(p) for p in sys.argv[1:3])
    # an archive may name a file twice; which copy a reader takes is not ours to guess
    problems = [f"named twice in {p}: {n}" for z, p in ((signed, sys.argv[1]), (unsigned, sys.argv[2]))
                for n, k in Counter(i.filename for i in z.infolist()).items() if k > 1]
    s = {i.filename: i for i in signed.infolist()}
    u = {i.filename: i for i in unsigned.infolist()}
    problems += [f"missing: {n}" for n in u if n not in s]
    problems += [f"added: {n}" for n in s if n not in u and not V1.fullmatch(n)]
    for n, i in u.items():
        if n in s and (s[n].compress_type != i.compress_type or signed.read(n) != unsigned.read(n)):
            problems.append(f"differs: {n}")
    for p in problems:
        print(p)
    print(f"{len(u)} files compared, {len(problems)} differences")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
