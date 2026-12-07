import I18n
open I18n

/-- For each catalog PO given, writes PO.lean.json: its Game.json as lean-i18n exports it
(`POFile.toJson`), or PO.lean.err if lean-i18n cannot read it. See tools/i18n_oracle.py. -/
def main (args : List String) : IO Unit := do
  for path in args do
    try
      let po ← POFile.read path
      IO.FS.writeFile (path ++ ".lean.json") po.toJson.compress
    catch e =>
      IO.FS.writeFile (path ++ ".lean.err") (toString e)
