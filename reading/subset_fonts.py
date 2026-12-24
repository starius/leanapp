"""Build the reader's two offline fallback fonts. See fonts.nix for pinned inputs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

SOURCE_SHA256 = 'd3d8256cdec8dbcb3552284bc6b20c734dd60c2ee9df83b5758e34807c4bac32'
FACES = {'ko': (1, 'KR'), 'zh': (2, 'SC')}


def characters(root, lang):
    catalog = json.loads((root / 'locales' / f'{lang}.json').read_text())
    actions = json.loads((root / 'ui.json').read_text())[lang]
    strings = list(catalog.values()) + list(actions.values())
    return {ord(c) for s in strings for c in s if ord(c) >= 0x3000}


def build(root, source, out):
    from fontTools import subset
    from fontTools.ttLib import TTFont

    if sha256(source.read_bytes()).hexdigest() != SOURCE_SHA256:
        raise ValueError('Expected Noto Sans CJK 2.004 variable OpenType collection')
    out.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for lang, (index, region) in FACES.items():
        wanted = characters(root, lang)
        with TTFont(source, fontNumber=index, recalcTimestamp=False) as font:
            assert font['name'].getDebugName(1) == 'Noto Sans CJK ' + region
            assert wanted <= font.getBestCmap().keys()
            options = subset.Options()
            options.hinting = False
            options.layout_features = []
            options.name_IDs = [0, 1, 2, 3, 4, 5, 6, 13, 14]
            reducer = subset.Subsetter(options)
            reducer.populate(unicodes=wanted)
            reducer.subset(font)
            family = 'Lean Reader ' + region
            for name in font['name'].names:
                value = {1: family, 3: family + ' 2.004', 4: family, 6: 'LeanReader' + region}.get(name.nameID)
                if value:
                    name.string = value.encode(name.getEncoding())
            font.flavor = 'woff2'
            dest = out / f'reader-{lang}.woff2'
            font.save(dest)
        # Record the cmap decoded from the output, never a copy of the request.
        with TTFont(dest) as result:
            actual = set(result.getBestCmap())
            assert wanted <= actual
            assert result['name'].getDebugName(1) == family
            assert 'Adobe' in result['name'].getDebugName(0)
            assert 'Open Font License' in result['name'].getDebugName(13)
            manifest[lang] = {'sha256': sha256(dest.read_bytes()).hexdigest(),
                              'characters': ''.join(map(chr, sorted(actual)))}
        print(f'{lang} {len(actual)} code points, {dest.stat().st_size} bytes')
    (out / 'coverage.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    build(Path(__file__).resolve().parent, args.source, args.out)
