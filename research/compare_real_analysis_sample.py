#!/usr/bin/env python3
"""Compare both elaboration paths for the full Lecture 25, Level 1 sample.

Pass --content a packed game or catalog containing games.json and tree/,
--lean its Lean 4.36.0 executable, and --output a JSON report path.
Only the sampleHintSequence option changes between the two temporary files.
Lean checks the proof twice. We compare its expression representations and
the trigger, text and visibility of each hint in this lesson.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile


LEVEL = Path('Game/Levels/L25Levels/L01.lean')
OPTION = 'set_option realAnalysis.sampleHintSequence true'
AXIOMS = ['Classical.choice', 'Quot.sound', 'propext']
PROBE = r'''
open Lean GameServer
run_meta do
  let hints := (← getCurLevel).hints
  unless hints.size == 51 do throwError "Expected 51 hints, got {hints.size}"
  let decl ← getConstInfo ``RealAnalysisGame.Integrable_of_UnifConv
  let some value := decl.value? (allowOpaque := true) | throwError "Missing proof"
  let axioms ← collectAxioms decl.name
  IO.FS.writeFile "axioms.txt" (String.intercalate "\n" (axioms.toList.map toString))
  let expressions ← IO.FS.Handle.mk "expressions.txt" .write
  let visibility ← IO.FS.Handle.mk "hints.txt" .write
  expressions.putStrLn (reprStr decl.type)
  expressions.putStrLn (reprStr value)
  for t in hints do
    visibility.putStrLn (reprStr (t.rawText, t.strict, t.hidden))
    expressions.putStrLn (reprStr t.text)
    expressions.putStrLn (reprStr t.goal.abstractMVarsResult.expr)
'''


def digest(data):
    return hashlib.sha256(data).hexdigest()


def compile_example(root, source, command, env):
    file = root / LEVEL
    file.parent.mkdir(parents=True)
    file.write_text(source + PROBE)
    subprocess.run([*command, LEVEL], cwd=root, env=env, check=True)
    axioms = sorted((root / 'axioms.txt').read_text().splitlines())
    if axioms != AXIOMS:
        raise ValueError(f'Unexpected axioms with iterator {root.name}: {axioms}')
    return {name: (root / (name + '.txt')).read_bytes() for name in ('expressions', 'hints')}


def summaries(results):
    return {name: {'bytes': len(data), 'sha256': digest(data)} for name, data in results.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--content', type=Path, required=True)
    parser.add_argument('--lean', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    content = args.content.resolve()
    lean = args.lean.resolve()
    catalog = json.loads((content / 'games.json').read_text())
    game, = [g for g in catalog if g['repo'].lower() == 'realanalysisgame']
    if subprocess.check_output([lean, '--githash'], text=True).strip() != game['leanGithash']:
        raise ValueError('Lean toolchain does not match this game')
    tree = content / 'tree'
    directory = tree / game['dir']
    path = directory / LEVEL
    source = path.read_text()
    if source.count(OPTION) != 1:
        raise ValueError('Expected one sampleHintSequence option in this lesson')
    ordinary_source = source.replace(OPTION, OPTION.replace('true', 'false'))
    search = os.pathsep.join(str(tree / name) for name in game['leanPath'])
    env = dict(os.environ, LEAN_PATH=search, LEAN_NUM_THREADS='2')
    command = [lean] + ['-D' + k + '=' + (str(v).lower() if isinstance(v, bool) else str(v))
                        for k, v in game['options'].items()]
    with tempfile.TemporaryDirectory() as tmp:
        enabled = compile_example(Path(tmp) / 'on', source, command, env)
        ordinary = compile_example(Path(tmp) / 'off', ordinary_source, command, env)
    report = {
        'content': str(content), 'revision': game['revision'],
        'lean': str(lean), 'leanGithash': game['leanGithash'], 'options': game['options'],
        'source': str(path), 'sourceSha256': digest(path.read_bytes()),
        'ordinarySourceSha256': digest(ordinary_source.encode()),
        'compactHintsSha256': digest((directory / 'Game/CompactHints.lean').read_bytes()),
        'axioms': AXIOMS, 'hints': 51,
        'equalProofTypeBodyHintExpressionsAndGoals': enabled['expressions'] == ordinary['expressions'],
        'equalOrderedRawTextsStrictAndHiddenFlags': enabled['hints'] == ordinary['hints'],
        'enabled': summaries(enabled), 'ordinary': summaries(ordinary),
        'passed': enabled == ordinary,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    if not report['passed']:
        raise SystemExit('The iterator changed the theorem or its hints')
    print('Theorem type and proof, all 51 hints and trigger expressions agree.')


if __name__ == '__main__':
    main()
