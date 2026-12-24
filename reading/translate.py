#!/usr/bin/env python3
"""Developer-only offline translation drafts; no model ships with the reader.

Use tools/translate_catalog.py's local NLLB pipeline, with complete inline
Lean excerpts and the Lean name protected in addition to its usual symbols.
Review the resulting dictionaries before copying them to reading/locales/.
"""
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import translate_catalog

translate_catalog.IMMUTABLE = re.compile(
    r'`[^`]+`|\bLean(?: 4)?\b|' + translate_catalog.IMMUTABLE.pattern)

# Segment sentences without splitting or collapsing newlines inside teaching code.
# The ordinary game templates already replace such code with placeholders.
ordinary_parts = translate_catalog.parts


def reader_parts(text):
    code = {}
    def hide(match):
        name = '«{reader_code_' + str(len(code)) + '}»'
        code[name] = match[0]
        return name
    masked = re.sub(r'`[^`]+`', hide, text)
    result = []
    for translatable, segment in ordinary_parts(masked):
        for name, literal in code.items():
            segment = segment.replace(name, literal)
        result.append((translatable, segment))
    return result


translate_catalog.parts = reader_parts
if __name__ == '__main__':
    translate_catalog.main()
