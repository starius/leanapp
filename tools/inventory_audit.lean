/-
The Lean part of inventory_audit.py, run after `import Game` in an installed game:
for the candidate names of each level (AUDIT_IN: {"WORLD": {"LEVEL": ["name", ...]}}), the
theorems they name in the level's scope (also with field notation: `X.symm` names X) that the
level's inventory does not offer: absent from the game's inventory, locked at the level (not yet
introduced), or disabled there. Names the level binds (the statement's and the variables'
binders) and the level's tactics are skipped. Writes the findings to AUDIT_OUT as JSON.
-/
open Lean Elab Command

namespace InventoryAudit

partial def idents : Syntax → Array Name
  | .ident _ _ n _ => #[n]
  | .node _ _ args => args.foldl (· ++ idents ·) #[]
  | _ => #[]

/-- the names that binders (`(x y : T)`, `{h : P}`, `⦃x⦄`, `[inst : C]`) in `stx` bind; not the
names in their types (`[InnerProductSpace_v V]` binds no name `InnerProductSpace_v`) -/
partial def binderNames (stx : Syntax) : Array Name :=
  let kinds := [``Lean.Parser.Term.explicitBinder, ``Lean.Parser.Term.implicitBinder,
    ``Lean.Parser.Term.strictImplicitBinder, ``Lean.Parser.Term.instBinder]
  match stx with
  | .node _ k args =>
    if kinds.contains k then idents stx[1] else args.foldl (· ++ binderNames ·) #[]
  | _ => #[]

end InventoryAudit

#eval show CommandElabM Unit from do
  let some inp ← IO.getEnv "AUDIT_IN" | throwError "AUDIT_IN is not set"
  let some out ← IO.getEnv "AUDIT_OUT" | throwError "AUDIT_OUT is not set"
  let cands ← match Json.parse (← IO.FS.readFile inp) with
    | .ok j => pure j
    | .error e => throwError e
  let env0 ← getEnv
  let mut rows : Array Json := #[]
  for (_, game) in GameServer.gameExt.getState env0 do
    for (worldId, world) in game.worlds.nodes do
      for (index, level) in world.levels do
        let names : Array String := match (cands.getObjValD worldId.toString).getObjValD (toString index) with
          | .arr a => a.filterMap fun (x : Json) => x.getStr?.toOption
          | _ => #[]
        -- the level's scope, as the game server elaborates the player's proof in it
        let env := env0.setMainModule level.module
        let scope := level.scope
        let bound := scope.varDecls.foldl (fun acc b => acc ++ InventoryAudit.binderNames b.raw)
          (InventoryAudit.binderNames level.goal.raw)
        let tiles := level.theorems.tiles ++ level.definitions.tiles
        let tactics := level.tactics.tiles.map (·.name)
        for s in names do
          let id := s.toName
          if id.isAnonymous || bound.contains (id.components.headD id) || tactics.contains id then
            continue
          for (n, _) in ResolveName.resolveGlobalName env scope.opts scope.currNamespace
              scope.openDecls id do
            -- the game server checks theorems only (GameServer/Runner.lean)
            let some (.thmInfo ..) := env.find? n | continue
            if some n == level.statementName then continue
            let status := match tiles.find? (·.name == n) with
              | none => "absent"
              | some t => if t.disabled then "disabled" else if t.locked then "locked" else "ok"
            if status == "ok" then continue
            rows := rows.push (Json.mkObj [("level", s!"{worldId}/{index}"), ("written", s),
              ("theorem", n.toString), ("status", status)])
  IO.FS.writeFile out ((Json.arr rows).compress ++ "\n")
