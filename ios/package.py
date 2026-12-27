#!/usr/bin/env python3
"""Put the iPhone app together: LeanOffline.app, and as an .ipa file.

  package.py --executable FILE --bundles DIR --pages DIR --version-properties FILE --out DIR
             [--simulator]

--bundles, --pages: from pack-inputs.py.
The app is not signed: that is done with the Apple account of who installs it (ios/README.md).
"""
import argparse
import plistlib
import shutil
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
MIN_IOS = "17.0"  # as in engine/build.py
# the client's languages: the web view tells the pages the one of these that the user prefers
LANGUAGES = ["en", "de", "es", "fr", "it", "ko", "pt-BR", "ru", "uk", "zh-Hans"]


def info(version, build, simulator):
    return {
        "CFBundleIdentifier": "app.leanoffline",
        "CFBundleName": "Lean Offline",
        "CFBundleDisplayName": "Lean Offline",
        "CFBundleExecutable": "LeanOffline",
        "CFBundlePackageType": "APPL",
        "CFBundleInfoDictionaryVersion": "6.0",
        "CFBundleShortVersionString": version,
        "CFBundleVersion": build,
        "CFBundleDevelopmentRegion": "en",
        "CFBundleLocalizations": LANGUAGES,
        "CFBundleSupportedPlatforms": ["iPhoneSimulator" if simulator else "iPhoneOS"],
        "MinimumOSVersion": MIN_IOS,
        "LSRequiresIPhoneOS": True,
        "UIDeviceFamily": [1, 2],
        "UIRequiredDeviceCapabilities": ["arm64"],
        "UILaunchScreen": {},
        "UISupportedInterfaceOrientations": [
            "UIInterfaceOrientationPortrait", "UIInterfaceOrientationLandscapeLeft",
            "UIInterfaceOrientationLandscapeRight"],
        "UISupportedInterfaceOrientations~ipad": [
            "UIInterfaceOrientationPortrait", "UIInterfaceOrientationPortraitUpsideDown",
            "UIInterfaceOrientationLandscapeLeft", "UIInterfaceOrientationLandscapeRight"],
        "UIApplicationSceneManifest": {"UIApplicationSupportsMultipleScenes": False},
        "CFBundleIcons": {"CFBundlePrimaryIcon": {"CFBundleIconFiles": ["AppIcon60x60"]}},
        "CFBundleIcons~ipad": {"CFBundlePrimaryIcon": {
            "CFBundleIconFiles": ["AppIcon60x60", "AppIcon76x76", "AppIcon83.5x83.5"]}},
        # the log in the Files app
        "UIFileSharingEnabled": True,
        "LSSupportsOpeningDocumentsInPlace": True,
        "ITSAppUsesNonExemptEncryption": False,
    }


def make_ipa(app, target):
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for p in sorted(p for p in app.rglob("*") if p.is_file()):
            entry = zipfile.ZipInfo(f"Payload/{app.name}/{p.relative_to(app).as_posix()}", (1980, 1, 1, 0, 0, 0))
            entry.create_system = 3  # Unix: the next field has the permissions
            entry.external_attr = (0o100755 if p.name == "LeanOffline" else 0o100644) << 16
            # the libraries are compressed already
            entry.compress_type = zipfile.ZIP_STORED if p.suffix == ".xz" else zipfile.ZIP_DEFLATED
            with p.open("rb") as source, z.open(entry, "w") as out:
                shutil.copyfileobj(source, out, 1 << 20)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ("executable", "bundles", "pages", "version-properties", "out"):
        ap.add_argument("--" + name, type=Path, required=True)
    ap.add_argument("--simulator", action="store_true")
    args = ap.parse_args()
    properties = dict(line.split("=", 1) for line in args.version_properties.read_text().split("\n") if "=" in line)
    version, build = properties["versionName"].strip(), properties["versionCode"].strip()

    app = args.out / "LeanOffline.app"
    (app / "bundles").mkdir(parents=True)
    shutil.copyfile(args.executable, app / "LeanOffline")
    (app / "LeanOffline").chmod(0o755)
    bundles = sorted(args.bundles.glob("*.tar.xz"))
    if not bundles:
        sys.exit(f"no bundles in {args.bundles}")
    for p in bundles:
        shutil.copyfile(p, app / "bundles" / p.name)
    for name in ("pages.bin", "pages.idx"):
        shutil.copyfile(args.pages / name, app / name)
    for p in (HERE / "app/icons").glob("*.png"):
        shutil.copyfile(p, app / p.name)
    (app / "Info.plist").write_bytes(plistlib.dumps(info(version, build, args.simulator)))
    (app / "PkgInfo").write_text("APPL????")
    if not args.simulator:
        ipa = args.out / f"lean-offline-{version}-unsigned.ipa"
        make_ipa(app, ipa)
        print(f"{ipa}: {ipa.stat().st_size / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
