// Which texts of the games the client's Markdown repair `closeFences` changes
// (client/markdown-fence.patch): every string of every game's gamedata, and its translation in
// every language of the game as the client renders it (code blocks put back for the `§n`
// placeholders, as `useGameTranslation` does). Runs the client's own function: its types
// stripped by the esbuild of the patched lean4game checkout.
//
//   node tools/fence_scan.mjs LEAN4GAME_DIR CONTENT_TREE [--expect N]
//
// LEAN4GAME_DIR: the patched checkout client/build-client.sh built (with node_modules);
// CONTENT_TREE: the content's `tree` (games/OWNER/REPO/...). Prints every changed text; with
// --expect, exits 1 unless exactly N texts change.
import fs from 'node:fs'
import path from 'node:path'
import { pathToFileURL } from 'node:url'

const [client, tree, flag, expected] = process.argv.slice(2)
const esbuild = await import(pathToFileURL(path.join(client, 'node_modules/esbuild/lib/main.js')).href)
const source = fs.readFileSync(path.join(client, 'client/src/utils/close-fences.ts'), 'utf8')
const js = (esbuild.transformSync ?? esbuild.default.transformSync)(source, { loader: 'ts', format: 'esm' }).code
const { closeFences } = await import('data:text/javascript,' + encodeURIComponent(js))

// client/src/utils/translation.ts
function extractCodeBlocks(input) {
  const blocks = []
  let index = 0
  const key = input.replace(/((?<!\\)(`+|\${1,2})([\s\S]*?)\2)/g, match => {
    blocks.push(match)
    return `§${index++}`
  })
  return { key, blocks }
}

function strings(x, out = []) {
  if (typeof x === 'string') out.push(x)
  else if (Array.isArray(x)) x.forEach(v => strings(v, out))
  else if (x && typeof x === 'object') Object.values(x).forEach(v => strings(v, out))
  return out
}

let changed = 0
for (const owner of fs.readdirSync(path.join(tree, 'games'))) {
  for (const repo of fs.readdirSync(path.join(tree, 'games', owner))) {
    const game = path.join(tree, 'games', owner, repo)
    const gamedata = path.join(game, '.lake/gamedata')
    const i18n = path.join(game, '.i18n')
    const catalogs = fs.existsSync(i18n)
      ? fs.readdirSync(i18n).filter(l => fs.existsSync(path.join(i18n, l, 'Game.json')))
          .map(l => [l, JSON.parse(fs.readFileSync(path.join(i18n, l, 'Game.json'), 'utf8'))])
      : []
    for (const file of fs.readdirSync(gamedata).filter(f => f.endsWith('.json'))) {
      const texts = new Set(strings(JSON.parse(fs.readFileSync(path.join(gamedata, file), 'utf8'))))
      for (const text of texts) {
        const rendered = [['source', text]]
        const { key, blocks } = extractCodeBlocks(text)
        for (const [lang, catalog] of catalogs) {
          const t = [key.replace(/\\/g, '\\\\'), key, text]
            .map(k => (Object.hasOwn(catalog, k) ? catalog[k] : undefined))
            .find(v => typeof v === 'string' && v)
          if (t) rendered.push([lang, t.replace(/(?<!\\)§(\d+)/g, (_, n) => blocks[Number(n)] ?? n)])
        }
        for (const [lang, r] of rendered) {
          if (closeFences(r) === r) continue
          changed++
          console.log(`${owner}/${repo} ${file} ${lang}: ${JSON.stringify(r.slice(-80))}`)
        }
      }
    }
  }
}
console.log(`${changed} texts changed`)
if (flag === '--expect' && changed !== Number(expected)) process.exit(1)
