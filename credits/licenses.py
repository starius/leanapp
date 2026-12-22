"""License files of the app's parts: finding them in a source tree or an npm tarball, and the
notices file (LICENSES.md followed by the license texts of every part). Shared by
credits/make_credits.py, which writes the notices into the APK, and tools/make_source_archive.py.
"""
import json
import tarfile
import io

LICENSE_PREFIXES = ("LICENSE", "LICENCE", "COPYING", "NOTICE")


def is_license(name):
    return name.upper().startswith(LICENSE_PREFIXES)


def license_files(d):
    """The license files at the top of the source tree `d`"""
    return sorted(p for p in d.iterdir() if p.is_file() and is_license(p.name))


def npm_packages(lock):
    """(name, version, resolved, integrity) of the packages of package-lock.json (a Path) that
    can be bundled into the client: not only development dependencies, not native binaries for
    a platform (`os`/`cpu`: build tools), not shipped inside another package's tarball."""
    seen = {}
    for path, p in bundled_entries(lock):
        name = path.rpartition("node_modules/")[2]
        seen[(name, p["version"])] = (name, p["version"], p["resolved"], p["integrity"])
    return sorted(seen.values())


def bundled_entries(lock):
    """(install path, entry) of the packages of package-lock.json that npm_packages lists"""
    for path, p in json.loads(lock.read_text())["packages"].items():
        if "node_modules/" not in path or p.get("dev") or p.get("devOptional") or p.get("link") \
                or p.get("inBundle") or "os" in p or "cpu" in p:
            continue
        yield path, p


def npm_installations(lock):
    """{(name, version): install path} of npm_packages, relative to the lock's directory: a
    version nested in another package's node_modules is at its own path, not the top-level one"""
    found = {}
    for path, p in bundled_entries(lock):
        found.setdefault((path.rpartition("node_modules/")[2], p["version"]), path)
    return found


def top_level(m):
    """The file name of a tarball member in the tarball's top directory, else None"""
    parts = m.name.removeprefix("./").split("/")
    return parts[1] if m.isfile() and len(parts) == 2 else None


def read_tarball(data):
    """([(file name, text)] of the license files at the top of a package tarball, its
    package.json or None)"""
    texts, package = [], None
    with tarfile.open(fileobj=io.BytesIO(data)) as t:
        for m in t.getmembers():
            f = top_level(m) or ""
            if is_license(f):
                texts.append((f, t.extractfile(m).read().decode(errors="replace")))
            elif f == "package.json":
                package = json.loads(t.extractfile(m).read())
    return sorted(texts), package


class Notices:
    """License texts by the parts they belong to; identical texts (up to whitespace) once"""

    def __init__(self):
        self.texts = {}  # normalized text: [text, [parts]]
        self.no_file = []

    def add(self, part, text):
        key = " ".join(text.split())
        if key:
            self.texts.setdefault(key, [text.strip(), []])[1].append(part)

    def parts(self):
        return {p for _, parts in self.texts.values() for p in parts}

    def render(self, terms):
        """The notices file: `terms` (LICENSES.md), then each license text with its parts"""
        rule, line = "=" * 78, "-" * 78
        notes = [terms.strip(), "", rule, "License texts", rule]
        for text, parts in sorted(self.texts.values(), key=lambda tp: tp[1][0]):
            notes += ["", line, "For: " + ", ".join(dict.fromkeys(parts)), line, "", text]
        if self.no_file:
            notes += ["", line, "npm packages without a license file (their declared license)", line, "",
                      "\n".join(self.no_file)]
        return "\n".join(notes) + "\n"
