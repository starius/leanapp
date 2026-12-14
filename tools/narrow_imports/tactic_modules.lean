/-
For narrowing a game's imports: the library modules behind its tactics.

  lake env lean --run tactic_modules.lean ROOT PREFIX TACTICS_FILE

Loads module ROOT (e.g. `Game`) and prints
  IMPORT m i      for each module m under PREFIX that imports module i outside PREFIX,
  KIND tok k mod  for each tactic syntax kind k whose first token tok is a line of TACTICS_FILE,
  ELAB tok d mod  for each tactic elaborator d of such a kind,
  MACRO tok d mod for each macro of such a kind,
  NOKIND tok [mod] for each line of TACTICS_FILE with no tactic kind; mod is the module of the
                  constant tok if there is one (an inventory may list definitions, e.g. `ite`).
-/
import Lean
open Lean Elab

unsafe def main (args : List String) : IO Unit := do
  let [root, pfx, tacs] := args | throw (IO.userError "usage: ROOT PREFIX TACTICS_FILE")
  initSearchPath (← findSysroot)
  -- the parser tables are built by the extensions' import functions
  enableInitializersExecution
  let env ← importModules (loadExts := true) #[{ module := root.toName }] {}
  let mods := env.header.moduleNames
  let pfxName := pfx.toName
  let modOf (n : Name) : String :=
    match env.getModuleIdxFor? n with
    | some i => toString mods[i.toNat]!
    | none => "?"
  for i in [0:mods.size] do
    let m := mods[i]!
    if pfxName.isPrefixOf m then
      for imp in env.header.moduleData[i]!.imports do
        if !pfxName.isPrefixOf imp.module then IO.println s!"IMPORT {m} {imp.module}"
  let (firsts, _) ← (Lean.Elab.Tactic.Doc.firstTacticTokens : CoreM (NameMap String)).toIO
    { fileName := "", fileMap := default } { env }
  IO.eprintln s!"{firsts.size} tactic kinds with a first token"
  let wanted := (← IO.FS.lines tacs).filter (· != "")
  let mut found : Std.HashSet String := {}
  for (kind, tok) in firsts do
    if wanted.contains tok then
      found := found.insert tok
      IO.println s!"KIND {tok} {kind} {modOf kind}"
      for e in Lean.Elab.Tactic.tacticElabAttribute.getEntries env kind do
        IO.println s!"ELAB {tok} {e.declName} {modOf e.declName}"
      for e in Lean.Elab.macroAttribute.getEntries env kind do
        IO.println s!"MACRO {tok} {e.declName} {modOf e.declName}"
  for t in wanted do
    if !found.contains t then
      IO.println s!"NOKIND {t}{if env.contains t.toName then " " ++ modOf t.toName else ""}"
