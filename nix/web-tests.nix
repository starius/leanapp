{ runCommand, nodejs, python3, appSources }:
runCommand "lean-offline-web-tests" { nativeBuildInputs = [ nodejs python3 ]; } ''
  cp -r ${appSources} source
  chmod -R u+w source
  cd source
  node --test web/tests/*.test.mjs ios/tests/*.test.mjs
  python3 -m unittest discover -s web/tests -p '*_test.py'
  touch $out
''
