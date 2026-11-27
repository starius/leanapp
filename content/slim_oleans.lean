/-
Slim the `.olean` files of module-system packages in place: the private part of every module
keeps what elaboration and the lean4game checks read, without proofs and compiler data.

Lean 4.36 maps all three parts of every `module` file and, for a non-module importer such as the
lean4game check document, uses the private part. After this rewrite the private part has
  * every declaration of the original private part, with the same kind, type and value (bodies
    of definitions, private declarations), except that the proof of every theorem is replaced
    by `sorryAx T false`. Proofs of imported theorems are not read when checking: the kernel
    does not recheck imports, and they are not reducible. They are most of the size;
  * the extension entries of the original private part, except those of the compiler-only
    extensions (`compilerOnly`), which are taken from the server part as an importing module
    would see them.
The `.olean` and `.olean.server` files come out byte-identical, and the `.ir` files (needed by
the compiler and the interpreter) are kept. This is a reduced library environment, not the one
the official server uses, and not one for auditing proofs: the library's theorems are
there without their proofs. content/check_env.lean checks it against the stock one per game,
and tools/diff_check.py checks every level.

(v0.2.0 to v0.3.0 used the server part as the private part. That exports theorems and
definitions that are not exposed as axioms, without private declarations: the game server then
skipped its inventory check for library theorems, which it only applies to theorems.)

  lean --run slim_oleans.lean DIR...

Every `X.olean` with an `X.olean.server` sibling is rewritten, and its original `X.olean.private`
must be there. Running it again changes nothing.
-/
import Lean
open Lean System

partial def walk (dir : FilePath) : IO (Array FilePath) := do
  let mut out := #[]
  for e in ← dir.readDir do
    if ← e.path.isDir then
      out := out ++ (← walk e.path)
    else
      out := out.push e.path
  return out

def moduleName (root f : FilePath) : Name :=
  let rel := (f.toString.drop (root.toString.length + 1)).toString
  (rel.dropEnd ".olean".length).toString.splitOn "/" |>.foldl Name.str .anonymous

/-- Extensions whose private-level entries are dropped (the server-level ones are kept): those
read only when generating code for new definitions, not when elaborating or checking proofs.
  * `LCNF.baseExt`, `monoExt`, `impureSigExt`: the compiler's intermediate code of library
    definitions (for inlining and specialization into new code; the `.ir` files are kept for
    the interpreter);
  * `functionSummariesExt`, `specCacheExt`: results of compiler analyses and specializations;
  * `inlineAttrs`, `nospecializeAttr`: code generation attributes;
  * `declMetaExt`: which declarations are `meta` (compile-time code of `module` files);
  * `extraModUses`: module uses recorded for import minimization tooling.
These are exactly the extensions whose private and server entries differ in core and Mathlib
apart from the ones elaboration reads. Same list in content/check_env.lean. -/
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

def slimModule (root f : FilePath) : IO Unit := do
  let server : FilePath := f.toString ++ ".server"
  let priv : FilePath := f.toString ++ ".private"
  let tmp (p : FilePath) : FilePath := p.toString ++ ".slim-tmp"
  unless ← priv.pathExists do
    throw <| IO.userError s!"{priv}: missing (the original private part is needed)"
  let #[(pubData, _), (serverData, _), (privData, _)] ← readModuleDataParts #[f, server, priv]
    | throw <| IO.userError s!"{f}: unexpected parts"
  let entries := privData.entries.filter (!compilerOnly ·.1) ++ serverData.entries.filter (compilerOnly ·.1)
  saveModuleDataParts (moduleName root f)
    #[(tmp f, pubData), (tmp server, serverData),
      (tmp priv, { privData with constants := privData.constants.map stubProof, entries })]
  for p in [f, server, priv] do
    IO.FS.rename (tmp p) p

def main (args : List String) : IO UInt32 := do
  if args.isEmpty then
    throw <| IO.userError "usage: slim_oleans DIR..."
  for d in args do
    let root : FilePath := d
    let mut modules := 0
    let mut before : Nat := 0
    let mut after : Nat := 0
    let files ← walk root
    for f in files do
      before := before + (← f.metadata).byteSize.toNat
    for f in files do
      if f.extension == some "olean" && (← (f.toString ++ ".server" : FilePath).pathExists) then
        slimModule root f
        modules := modules + 1
    for f in ← walk root do
      after := after + (← f.metadata).byteSize.toNat
    IO.println s!"{d}: {modules} modules, {before / 1000000} MB -> {after / 1000000} MB"
  return 0
