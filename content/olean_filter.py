"""The bundles' filter for Lean's .olean files (`"filter": "olean-ptr"` in the index), which makes
them compress about 9% smaller; ContentStore.kt (OleanFilter) and tools/install_emulate.py undo it.

An .olean file (also .olean.server, .olean.private) is a compacted region that Lean maps at the
base address in its header (the 8 bytes at 0x50). Objects refer to each other by absolute
address, base + offset, and mostly to objects written shortly before. The filter replaces every
8-byte-aligned word w after the header (from 0x58) with base <= w < base + size, at file offset
pos, by base + ((pos - (w - base)) mod size): the distance back instead of the address. For each
pos this maps [base, base + size) onto itself, and applying it twice gives the word back, so the
same function encodes and decodes and words outside the range (or a file without the header)
stay as they are.
"""
import numpy as np

HEADER = 0x58


def apply(data: bytes) -> bytes:
    """The file filtered (or unfiltered: the filter is its own inverse)."""
    if len(data) < HEADER or data[:5] != b"olean":
        return data
    base = int.from_bytes(data[0x50:HEADER], "little")
    size = len(data)
    n = (size - HEADER) // 8
    if n == 0 or base + size >= 1 << 63:
        return data
    words = np.frombuffer(data, dtype="<u8", count=n, offset=HEADER).copy()
    pos = np.arange(HEADER, HEADER + 8 * n, 8, dtype=np.uint64)
    b, s = np.uint64(base), np.uint64(size)
    hit = (words >= b) & (words < b + s)
    words[hit] = b + (pos[hit] + s - (words[hit] - b)) % s
    return data[:HEADER] + words.tobytes() + data[HEADER + 8 * n:]


def is_olean(name: str) -> bool:
    return name.endswith((".olean", ".olean.server", ".olean.private"))
