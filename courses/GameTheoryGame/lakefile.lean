import Lake
open Lake DSL

require "hhu-adam" / GameServer from git
  "https://github.com/hhu-adam/GameServer.git" @ "v4.36.0"
require "leanprover-community" / mathlib @ git "v4.36.0"

package Game where
  leanOptions := #[⟨`linter.all, false⟩, ⟨`pp.showLetValues, true⟩, ⟨`tactic.hygienic, false⟩]
  moreLeanArgs := #["-Dtrace.debug=false"]
  moreServerOptions := #[⟨`trace.debug, true⟩]

@[default_target]
lean_lib Game where
  needs := #[`@GameServer/GameServer]
