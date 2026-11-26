/-
Slim the `.olean` files of module-system packages in place: the private part of every module
becomes an alias of its server part (a few bytes instead of proofs, private declarations and
compiler data).

Lean 4.36 maps all three parts of every `module` file and, for a non-module importer such as the
lean4game check document, uses the private part. After this rewrite that importer gets the
server-level data in its place: the exported declarations (no private declarations, no bodies of
theorems or of definitions that are not exposed) plus the extension entries exported at server
level. This is a reduced library environment, not the one the official server uses; it is
validated per game with tools/diff_check.py. The `.olean` and `.olean.server` files come out
byte-identical, and the `.ir` files (needed by the compiler and the interpreter) are kept.

  lean --run slim_oleans.lean DIR...

Every `X.olean` with an `X.olean.server` sibling is rewritten (`X.olean.private` may be missing);
running it again changes nothing. (Dropping `.ir` too does not work: compiling code that inlines
library functions needs the IR of their private helpers.)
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

def slimModule (root f : FilePath) : IO Unit := do
  let server : FilePath := f.toString ++ ".server"
  let priv : FilePath := f.toString ++ ".private"
  let tmp (p : FilePath) : FilePath := p.toString ++ ".slim-tmp"
  let #[(pubData, _), (serverData, _)] ← readModuleDataParts #[f, server]
    | throw <| IO.userError s!"{f}: unexpected parts"
  saveModuleDataParts (moduleName root f)
    #[(tmp f, pubData), (tmp server, serverData), (tmp priv, serverData)]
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
