{ runCommand, python3, nodejs, readingSrc, lean, translationTools }:
runCommand "lean-offline-reading-course" { nativeBuildInputs = [ python3 nodejs lean ]; } ''
  python3 ${readingSrc}/build.py --out $out
  # These are complete examples, not the intentionally incomplete reading fragments.
  lean $out/Examples.lean
  python3 ${readingSrc}/tests/native.py
  PYTHONPATH=${translationTools}/tools:${translationTools}/content \
    python3 -m unittest discover -s ${readingSrc}/tests -p '*_test.py'
  LEAN_READER_DIST=$out node --test ${readingSrc}/tests/*.test.mjs
''
