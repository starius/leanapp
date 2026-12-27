import Lean.Server.FileWorker

/-!
The app's entry point to Lean's file worker (`lean --worker FILE`) inside the app's own process:
iOS apps cannot start other programs. It does what `Lean.shellMain` and
`Lean.Server.FileWorker.workerMain` do, with the caller's streams instead of the process's, and
returns when the input ends instead of ending the process.
-/

open Lean

namespace LeanOffline

/-- Adds `name=value`, as after `lean -D` (`Lean.setConfigOption` of `Lean/Shell.lean`). -/
def setConfigOption (opts : Options) (arg : String) : IO Options := do
  let name :: rest := arg.splitOn "=" | throw <| .userError "invalid option"
  if rest.isEmpty then
    throw <| .userError s!"invalid option '{arg}', it must contain '='"
  let name := name.toName
  let val := "=".intercalate rest
  if let some decl := (← getOptionDecls).find? name then
    Language.Lean.setOption opts decl name val
  else
    -- the imports may register it: the elaborator validates it then
    return opts.set name val

/--
Runs a file worker until its input ends. `searchPath` are the folders of the libraries, `options`
are `name=value`.
-/
@[export lean_offline_run_worker]
unsafe def runWorker (searchPath options : Array String) (i o e : IO.FS.Stream) : IO UInt32 := do
  try
    enableInitializersExecution
    searchPathRef.set (searchPath.toList.map System.FilePath.mk)
    let mut opts : Options := {}
    for option in options do
      opts ← setConfigOption opts option
    Server.FileWorker.initAndRunWorker i o e opts
    return 0
  catch err =>
    e.putStrLn err.toString
    return 1

end LeanOffline
