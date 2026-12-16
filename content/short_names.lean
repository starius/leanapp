/-
The shortest names by which each level of a lean4game game can name its inventory's theorems.

The game server checks a proof in the scope of its level (`GameLevel.scope`: the namespace, the
`open` declarations and the `variable`s around the level's `Statement`), in a document made of
the level's source and the proof. For every level and every theorem of its inventory without
an `insert` text of its own, this finds the shortest suffix of the theorem's full name
(`or_inl`, then `GameLogic.or_inl`, ...) such that
  * Lean resolves it in the level's scope to that theorem and nothing else: the whole result of
    `ResolveName.resolveGlobalName` is the theorem with no field access, with the level's
    module as the main module, so that the level's private declarations count as in its
    document;
  * its first component is not an identifier of the level's statement or `variable`s (a
    hypothesis of that name would shadow it);
  * none of the names Lean looks up for it (under each enclosing namespace, at the root, in each
    opened namespace) is an alias (`export`).
Names with the same last component in two open namespaces (`Set.subset_iff`,
`Finset.subset_iff`) therefore keep their namespace. The environment is the whole game's, which
has every declaration that a level's document has and maybe more, among them the theorem itself
(the client inserts only unlocked ones). Lean takes the first of these lookups that finds
anything; without aliases each finds declarations, and at the level it finds a part of what it
finds here, which still has the theorem. So where the name is the theorem and nothing else
here, it is at the level too. An alias could be made by a later `export` and win a lookup here
that finds nothing at the level, where a later lookup could then find another declaration.

pack_game.py runs it in the built game with `import Game` put before this text:

  SHORT_NAMES_OUT=FILE lean FILE.lean

and it writes FILE: `{"WORLD": {"LEVEL": {"Full.name": "short", ...}, ...}, ...}`, only the
theorems whose shortest name differs from the full one. pack_game.py puts each into the
theorem's `insert` in the level's data, which the client inserts for the inventory's arrow.
Without SHORT_NAMES_OUT it does nothing (tools/short_names_test.py uses the functions).
-/
open Lean Elab Command

namespace ShortNames

partial def idents : Syntax → Array Name
  | .ident _ _ n _ => #[n]
  | .node _ _ args => args.foldl (· ++ idents ·) #[]
  | _ => #[]

/-- the suffixes of `n`, shortest first: `c`, `b.c`, `a.b.c` for `a.b.c` -/
def suffixes (n : Name) : List Name :=
  let parts := n.components
  (List.range parts.length).map fun k =>
    (parts.drop (parts.length - 1 - k)).foldl (fun acc p => acc ++ p) Name.anonymous

def firstComponent (n : Name) : Name :=
  n.components.headD n

/-- `n` and the namespaces around it, innermost first, the root last -/
def enclosing : Name → List Name
  | n@(.str p _) => n :: enclosing p
  | n@(.num p _) => n :: enclosing p
  | .anonymous => [.anonymous]

/-- the names Lean looks up for `s` in `scope` (ResolveName.resolveGlobalName) -/
def lookedUp (scope : Scope) (s : Name) : List Name :=
  (enclosing scope.currNamespace).map (· ++ s) ++
    scope.openDecls.filterMap fun
      | .simple ns _ => some (ns ++ s)
      | .explicit id declName => if id == s then some declName else none

/-- the shortest suffix of `full` that names it in `scope` (see above); `bound` are the names a
proof has as local hypotheses, `levelModule` is the module of the level's document. (The text
is parsed after `import Game`, whose notations add tokens: NumberTheoryGame's `(mod` would
swallow a binder `(module ...)`.) -/
def shortName (env : Environment) (levelModule : Name) (scope : Scope) (full : Name)
    (bound : Array Name) : Option Name :=
  let env := env.setMainModule levelModule
  (suffixes full).find? fun s =>
    !bound.contains (firstComponent s) &&
      (lookedUp scope s).all (fun n => (getAliases env n false).isEmpty) &&
      ResolveName.resolveGlobalName env scope.opts scope.currNamespace scope.openDecls s ==
        [(full, [])]

/-- the local names a proof of the level has: the statement's and the `variable`s' identifiers -/
def boundNames (goal : Syntax) (scope : Scope) : Array Name :=
  scope.varDecls.foldl (fun acc b => acc ++ idents b.raw) (idents goal)

end ShortNames

#eval show CommandElabM Unit from do
  let some out ← IO.getEnv "SHORT_NAMES_OUT" | return
  let env ← getEnv
  let mut worlds : List (String × Json) := []
  for (_, game) in GameServer.gameExt.getState env do
    for (worldId, world) in game.worlds.nodes do
      let mut levels : List (String × Json) := []
      for (index, level) in world.levels do
        let bound := ShortNames.boundNames level.goal.raw level.scope
        let mut names : List (String × Json) := []
        for tile in level.theorems.tiles do
          if tile.insert.isSome then continue
          if let some s := ShortNames.shortName env level.module level.scope tile.name bound then
            if s != tile.name then
              names := (tile.name.toString, Json.str s.toString) :: names
        unless names.isEmpty do
          levels := (toString index, Json.mkObj names) :: levels
      unless levels.isEmpty do
        worlds := (worldId.toString, Json.mkObj levels) :: worlds
  IO.FS.writeFile out ((Json.mkObj worlds).pretty ++ "\n")
