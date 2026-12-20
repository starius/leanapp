# Working rules for Lean Offline

These rules preserve the user's standing requests. A newer explicit user
instruction takes precedence. Apply them to both existing work and new courses.

## Teach the subject

- A game teaches its field: game theory, Bitcoin, biology, cryptography or
  mathematics. It must not become a tutorial for a particular Lean library.
  Libraries are implementation tools. Introduce fundamental concepts, meaningful
  examples, assumptions and reasoning before implementation-specific vocabulary.
- Organize subject courses into a coherent progression with stated prerequisites,
  small exercises, useful hints and capstones. Distinguish a complete curriculum
  from a pilot or a narrower subset. Do not advertise missing material as taught.
- Assume students are new to the subject and have only basic Lean knowledge.
  Explain a new concept, function, its arguments and notation before asking the
  student to use it. Give a concrete worked example, table or diagram when it
  makes the representation clearer; students must not have to guess an API.
- Lessons may rely on earlier worlds and levels of the same game. Do not assume
  another game was played or remembered. Include brief Lean reminders in early
  worlds and reminders of subject prerequisites when they first become useful.
- Provide enough hints to solve every task. Begin with the idea, then offer
  optional hints that move toward the next tactic. Avoid revealing a complete
  answer immediately. Attach guidance to actual intermediate proof states and
  branches; use matched variable names when suggesting tactics.
- Check hint matching and progressive reveal through the real proof API and UI,
  including partial proofs. Counting hints or successfully replaying the final
  reference alone does not establish that a lesson is learnable.
- Reuse existing games and proved mathematics where suitable, but review the exact
  definitions and assumptions. Preserve the intended mathematics rather than
  weakening a statement to make a port or reference proof pass.
- Collaborate with Astra 6.3 Ultra on new-game implementation and substantive
  course/translation review, as requested for this project's games. Give reviewers
  concrete source pins and ask for mathematical and teaching-quality checks.

## Shared Android and desktop content

- Add games to both the Android APK and the standalone desktop web bundle through
  one shared catalog/configuration. Do not copy game lists between platforms.
- Put each game in the appropriate existing group and order it with its actual
  prerequisites and difficulty in mind.
- The web edition runs Lean entirely in browser WebAssembly. It must work offline
  with local files and no external proof backend. A local Python server only
  serves static HTTP files. Use the desktop layout in desktop browsers.
- Keep the build Nixified and reproducible. Maintain compatible Lean/GameServer
  libraries for the bundled engines. Consider later GitHub Pages hosting when
  choosing static paths, but do not deploy or publish without an instruction.
- Keep resource use and startup time in view. Measure representative cold/warm
  loading and long sessions; describe memory samples and timing limits honestly.
- Preserve tap-to-copy and its brief visible copied indication.

## Languages, illustrations and quality

- New games need the existing ten languages: de, en, es, fr, it, ko, pt-BR, ru, uk
  and zh. Add translations through the shared content pipeline.
- Review domain vocabulary in context, not word by word. For example, a
  mathematical product is Russian «произведение» and Ukrainian «добуток», not a
  consumer product. Preserve Lean code, placeholders, symbols, links and markup.
- Each game needs a main-screen cover. Use the image-generation skill for new
  original illustrations when no suitable cover exists; save project assets,
  prompts and provenance in the repository and use them on both platforms.
- Verify authored reference proofs, rejected incorrect submissions, level goals,
  inventory, progression, translations and covers. Exercise both native Lean and
  browser WebAssembly, including revisits. Check APK/web content parity.
- Distinguish source inspection, native checks, browser checks, Android-device
  checks and native-speaker review. Do not imply that one certifies the others.

## Deliveries, paths and research

- Commit completed, reviewable work before delivering it. Do not leave delivered
  changes uncommitted unless the user explicitly requests that.
- Write a concise commit subject of at most 72 characters. Hard-wrap commit body
  prose at 72 columns, with a blank line after the subject and between paragraphs.
  Keep an indivisible URL/token intact rather than corrupting it to meet the width.
- Do not rewrite published history or push changes without authorization. The
  user's current authorization to reword unpublished messages applies to the
  specified history range, not to arbitrary future rewrites.
- Always give full absolute paths when mentioning local files or deliverables.
  Prefer clickable file links with full paths. Include the desktop ZIP path when
  delivering a web bundle and the signed APK path when delivering an APK.
- Use the existing release-signing material in `/home/user/leanapp-signing` for
  authorized APK deliveries. Never print or commit signing passwords or keys, or
  place them in the Nix store. Verify the resulting signature and package.
- Save research and plans in `research/` and commit them. Record useful discovered
  projects, exact source revisions, licenses, Lean-version/porting needs,
  languages and validation limits so they remain useful for future additions.
- Honor planning-only requests: research and commit the plan, but wait for an
  implementation instruction before changing games or release artifacts.
