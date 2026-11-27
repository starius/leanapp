/-
Structural check of a reduced library environment (slim_oleans.lean) against the stock one.

Imports the given modules as the lean4game check document does (private level, search path from
LEAN_PATH only). For every imported module it normalizes the loaded module data as slim_oleans
does (theorem proofs replaced by `sorryAx T false`, the entries of `compilerOnly` extensions
dropped) and writes it to OUTDIR/<module>.olean. The stock and the installed environment are
equivalent for checking when these files are byte-identical: same declarations with all their
fields (kind, universe parameters, type, value, reducibility hints, safety, constructor and
recursor data) and the same extension entries, apart from proofs and compiler data.

OUTDIR/digest.txt lists every declaration, tab-separated: name, kind, universe parameters,
hashes of type and value (to see which ones differ when the module files do), and its module.
OUTDIR/imports.txt lists every module with its direct imports. diff_check.py reads both: the
kinds, and which declarations exist at a level (those of the level module's imports).

  LEAN_PATH=... lean --run check_env.lean OUTDIR Game GameServer
-/
import Lean
open Lean

/-- The same list as in slim_oleans.lean. -/
def compilerOnly (n : Name) : Bool :=
  ["Lean.Compiler.LCNF.baseExt", "Lean.Compiler.LCNF.monoExt", "Lean.Compiler.LCNF.impureSigExt",
   "Lean.Compiler.LCNF.UnreachableBranches.functionSummariesExt",
   "_private.Lean.Compiler.LCNF.Specialize.0.Lean.Compiler.LCNF.Specialize.specCacheExt",
   "Lean.Compiler.inlineAttrs", "Lean.Compiler.nospecializeAttr",
   "_private.Lean.Compiler.MetaAttr.0.Lean.declMetaExt",
   "_private.Lean.ExtraModUses.0.Lean.extraModUses"].contains n.toString

def stubProof : ConstantInfo → ConstantInfo
  | .thmInfo v => .thmInfo { v with value := mkApp2 (mkConst ``sorryAx [Level.zero]) v.type (mkConst ``Bool.false) }
  | c => c

def kind : ConstantInfo → String
  | .thmInfo _ => "theorem" | .axiomInfo _ => "axiom" | .defnInfo _ => "def"
  | .opaqueInfo _ => "opaque" | .quotInfo _ => "quot" | .inductInfo _ => "inductive"
  | .ctorInfo _ => "ctor" | .recInfo _ => "rec"

unsafe def main (args : List String) : IO UInt32 := do
  let outDir :: mods := args | throw <| IO.userError "usage: check_env OUTDIR MODULE..."
  enableInitializersExecution
  let paths := ((← IO.getEnv "LEAN_PATH").getD "").splitOn ":" |>.filter (· != "")
  searchPathRef.set (paths.map System.FilePath.mk)
  let env ← importModules (mods.toArray.map fun m => ({ module := m.toName } : Import)) {}
    (loadExts := true)
  IO.FS.createDirAll outDir
  for h : i in [:env.header.moduleData.size] do
    let md := env.header.moduleData[i]
    let mod := env.header.moduleNames[i]!
    saveModuleDataParts mod #[((outDir : System.FilePath) / s!"{mod}.olean",
      { md with constants := md.constants.map stubProof, entries := md.entries.filter (!compilerOnly ·.1) })]
  let mut moduleOf : Std.HashMap Name Name := {}
  let mut imports : Array String := #[]
  for h : i in [:env.header.moduleData.size] do
    let md := env.header.moduleData[i]
    let mod := env.header.moduleNames[i]!
    for n in md.constNames do
      moduleOf := moduleOf.insert n mod
    imports := imports.push s!"{mod}\t{" ".intercalate (md.imports.map (toString ·.module)).toList}"
  let mut lines : Array String := #[]
  for (n, c) in env.constants.map₁.toList do
    let value := match c with
      | .thmInfo _ => "-"
      | _ => (c.value? (allowOpaque := true)).map (fun (v : Expr) => toString v.hash) |>.getD "-"
    lines := lines.push s!"{n}\t{kind c}\t{c.levelParams}\t{c.type.hash}\t{value}\t{(moduleOf.get? n).getD .anonymous}"
  IO.FS.writeFile ((outDir : System.FilePath) / "digest.txt") ("\n".intercalate (lines.qsort (· < ·)).toList ++ "\n")
  IO.FS.writeFile ((outDir : System.FilePath) / "imports.txt") ("\n".intercalate (imports.qsort (· < ·)).toList ++ "\n")
  IO.println s!"{env.constants.map₁.size} declarations, {env.header.moduleData.size} modules"
  return 0
