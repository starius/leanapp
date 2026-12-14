/-
The library modules a game's declarations use (narrow_game.sh).

  lake env lean --run used_modules.lean ROOT PREFIX TOKENS_FILE

Loads module ROOT (e.g. `Game`) and lists, one per line, the modules outside PREFIX (e.g. `Game`)
that define a constant which
  * occurs in the type or value of a constant of a module under PREFIX, or
  * is named by a token of TOKENS_FILE (one identifier per line: every identifier of the game's
    sources, so that names its inventory and documentation refer to are kept too).
Each line: module, then the number of constants used from it.
-/
import Lean
open Lean

def main (args : List String) : IO Unit := do
  let [root, pfx, tokens] := args | throw (IO.userError "usage: ROOT PREFIX TOKENS_FILE")
  initSearchPath (← findSysroot)
  let rootName := root.toName
  let pfxName := pfx.toName
  let env ← importModules #[{ module := rootName }] {}
  let mods := env.header.moduleNames
  let inGame (n : Name) : Bool :=
    match env.getModuleIdxFor? n with
    | some i => pfxName.isPrefixOf mods[i.toNat]!
    | none => false
  let mut used : NameSet := {}
  for (n, ci) in env.constants.map₁.toList do
    if inGame n then
      for c in ci.type.getUsedConstants do used := used.insert c
      if let some v := ci.value? (allowOpaque := true) then
        for c in v.getUsedConstants do used := used.insert c
  for line in (← IO.FS.lines tokens) do
    if line != "" then
      let n := line.toName
      if env.contains n then used := used.insert n
  let mut count : Std.HashMap Name Nat := {}
  for c in used do
    if let some i := env.getModuleIdxFor? c then
      let m := mods[i.toNat]!
      if !pfxName.isPrefixOf m then
        count := count.insert m (count.getD m 0 + 1)
  for (m, k) in count.toList do
    IO.println s!"{m} {k}"
