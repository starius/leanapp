# The pages of the iPhone app (ios/pages, web/package.py --bundles)
{ runCommand, python3, appSources, client, console, content, credits, bundles }:
runCommand "lean-offline-ios-pages" { nativeBuildInputs = [ python3 ]; } ''
  python3 ${appSources}/web/package.py --client ${client} --bundles ${bundles}/index.json \
    --content ${content} --console ${console} --credits ${credits} --out $out
''
