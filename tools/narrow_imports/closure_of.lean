/- The modules that importing every module of FILE (one per line) loads.
  lake env lean --run closure_of.lean FILE -/
import Lean
open Lean

def main (args : List String) : IO Unit := do
  let [file] := args | throw (IO.userError "usage: FILE")
  initSearchPath (← findSysroot)
  let imports := ((← IO.FS.lines file).filter (· != "")).map fun m => ({ module := m.toName } : Import)
  let env ← importModules imports {}
  for m in env.header.moduleNames do IO.println m
