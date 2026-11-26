/-
Static check for slimmed libraries: every function that interpreted code can call must still have
an IR declaration the interpreter finds.

Imports the given modules (with the search path taken from LEAN_PATH only, no toolchain sysroot),
collects the callees of the IR of every module outside the `native` packages (code that runs in
the interpreter), and looks each one up in the IR declaration map. Native packages are the
ones compiled into the engine library (core: Init, Std, Lean, Lake); their own internal calls
never go through the interpreter.

  LEAN_PATH=... lean --run check_ir_refs.lean Game GameServer

Prints the missing callees and the modules calling them; exits 1 if there are any.
-/
import Lean
open Lean IR

def nativeRoots : List Name := [`Init, `Std, `Lean, `Lake]

def isNative (m : Name) : Bool := nativeRoots.contains m.getRoot

unsafe def main (args : List String) : IO UInt32 := do
  enableInitializersExecution
  let paths := ((← IO.getEnv "LEAN_PATH").getD "").splitOn ":" |>.filter (· != "")
  searchPathRef.set (paths.map System.FilePath.mk)
  let imports := args.toArray.map fun m => ({ module := m.toName } : Import)
  let env ← importModules imports {} (loadExts := true)
  let mut missing : Std.HashMap Name (Array Name) := {}
  let mut interpreted := 0
  let mut checked : NameSet := {}
  for h : idx in [:env.header.moduleNames.size] do
    let modName := env.header.moduleNames[idx]
    if isNative modName then continue
    let decls := declMapExt.getModuleIREntries env idx ++ declMapExt.getModuleEntries env idx
    interpreted := interpreted + decls.size
    for callee in collectUsedDecls env decls.toList do
      if checked.contains callee then continue
      checked := checked.insert callee
      if (findEnvDecl env callee).isNone then
        missing := missing.insert callee ((missing.getD callee #[]).push modName)
  IO.println s!"{interpreted} interpreted IR declarations, {checked.size} distinct callees, {missing.size} missing"
  for (n, ms) in missing.toList.take 50 do
    IO.println s!"  missing {n} (called from {ms})"
  return if missing.isEmpty then 0 else 1
