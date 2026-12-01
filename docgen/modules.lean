import Mathlib
open Lean Meta

/-!
The modules whose documentation the games link to (docgen/build_docs.py): with Mathlib's
environment, each request line of the file ARGS[0] is answered by a line of ARGS[1].

* `decl NAME` → `decl NAME MODULE`, or `decl NAME ?` if there is no such declaration;
* `tactic NAME` → `tactic NAME MODULE...`: the modules of the tactic syntaxes whose documentation
  name (the first keyword, as doc-gen4's `tactics.html#userName-NAME` and Lean's tactic
  documentation have it) is NAME;
* `module NAME` → `module NAME yes` or `module NAME no`.
-/

/-- A declaration name as `Name.toString` writes it, also with `«»` escapes -/
def parseName (s : String) : Name :=
  match Syntax.decodeNameLit ("`" ++ s) with
  | some n => n
  | none => s.toName

unsafe def main (args : List String) : IO UInt32 := do
  let [requests, answers] := args | IO.eprintln "usage: modules REQUESTS ANSWERS"; return 2
  enableInitializersExecution
  initSearchPath (← findSysroot)
  let env ← importModules #[{ module := `Mathlib }] {} (loadExts := true)
  let moduleOf (n : Name) : Option Name :=
    env.getModuleIdxFor? n |>.map fun i => env.header.moduleNames[i.toNat]!
  let ctx : Core.Context := { fileName := "<docs>", fileMap := default, maxHeartbeats := 0 }
  let (tactics, _) ← (Elab.Tactic.Doc.allTacticDocs).toIO ctx { env }
  let mut out := #[]
  for line in ← IO.FS.lines requests do
    match line.splitOn " " with
    | ["decl", n] =>
      out := out.push s!"decl {n} {(moduleOf (parseName n)).map toString |>.getD "?"}"
    | ["tactic", n] =>
      let mods := tactics.filter (·.userName == n) |>.filterMap (moduleOf ·.internalName)
      out := out.push (mods.foldl (fun s m => s ++ " " ++ toString m) s!"tactic {n}")
    | ["module", m] =>
      out := out.push s!"module {m} {if env.header.moduleNames.contains m.toName then "yes" else "no"}"
    | _ => IO.eprintln s!"bad request: {line}"; return 2
  IO.FS.writeFile answers ("\n".intercalate out.toList ++ "\n")
  return 0
