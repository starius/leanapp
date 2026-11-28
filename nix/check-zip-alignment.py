#!/usr/bin/env python3
"""Check that every stored (uncompressed) entry of an APK starts at a 4-byte boundary and a
stored native library at a 16 KiB one, as zipalign -c -P 16 4 does.

  check-zip-alignment.py APK
"""
import struct, sys, zipfile


def main():
    bad = []
    with open(sys.argv[1], "rb") as fh, zipfile.ZipFile(fh) as z:
        for i in z.infolist():
            if i.compress_type != zipfile.ZIP_STORED:
                continue
            fh.seek(i.header_offset)
            sig, = struct.unpack("<I", fh.read(4))
            if sig != 0x04034B50:
                sys.exit(f"{i.filename}: no local header")
            fh.seek(i.header_offset + 26)
            name_len, extra_len = struct.unpack("<HH", fh.read(4))
            data = i.header_offset + 30 + name_len + extra_len
            align = 16384 if i.filename.endswith(".so") else 4
            if data % align:
                bad.append(f"{i.filename} at {data} (not a multiple of {align})")
    if bad:
        sys.exit("misaligned entries:\n  " + "\n  ".join(bad))
    print("alignment ok")


if __name__ == "__main__":
    main()
