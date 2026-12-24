// Generate cases with catalog-cases.py, then test the complete packaged catalog.
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { recordRequests } from './cdp-requests.mjs'
const [url, casesPath] = process.argv.slice(2)
if (!casesPath) throw Error('usage: node web/tests/browser-catalog.mjs BUNDLE_URL CASES.json [--game=OWNER/REPO] [--world-ends]')
const cases = JSON.parse(await readFile(casesPath, 'utf8'))
const gameFilter = process.argv.find(arg => arg.startsWith('--game='))?.slice(7).toLowerCase()
let selected = gameFilter ? cases.filter(c => c.game.toLowerCase() === gameFilter) : cases
if (process.argv.includes('--world-ends')) {
  const worlds = Map.groupBy(selected, c => `${c.game}/${c.world}`)
  const ends = new Set([...worlds.values()].flatMap(levels => [levels[0], levels.at(-1)]))
  selected = selected.filter(c => ends.has(c))
}
assert.ok(selected.length, 'No reference case for ' + gameFilter)
const devtools = process.env.LEAN_BROWSER_DEBUG_URL || 'http://localhost:9222'
// about:blank first: the bundle is opened once the page's and its workers' requests are recorded
const target = await fetch(`${devtools}/json/new?about:blank`, { method: 'PUT' }).then(r => r.json())
const socket = new WebSocket(target.webSocketDebuggerUrl)
await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = reject })
let nextId = 0
const pending = new Map(), requests = []
let connectionFailure
function failPending(error) {
  connectionFailure = error
  for (const p of pending.values()) { clearTimeout(p.timer); p.reject(error) }
  pending.clear()
}
socket.onclose = () => failPending(Error('Browser debugging connection closed'))
socket.onerror = () => failPending(Error('Browser debugging connection failed'))
socket.onmessage = ({ data }) => {
  const m = JSON.parse(data)
  if (m.method === 'Inspector.targetCrashed' || m.method === 'Inspector.detached') {
    failPending(Error(`${m.method}: ${JSON.stringify(m.params)}`))
  }
  if (m.method === 'Network.requestWillBeSent') requests.push(m.params.request.url)
  if (m.id && pending.has(m.id)) {
    const p = pending.get(m.id); pending.delete(m.id); clearTimeout(p.timer)
    if (m.error) p.reject(Error(m.error.message)); else p.resolve(m.result)
  }
}
function call(method, params = {}) {
  if (connectionFailure) return Promise.reject(connectionFailure)
  const id = ++nextId
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => { pending.delete(id); reject(Error(`Timed out: ${method}`)) }, 600000)
    pending.set(id, { resolve, reject, timer }); socket.send(JSON.stringify({ id, method, params }))
  })
}
async function evaluate(expression) {
  const result = await call('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true })
  if (result.exceptionDetails) throw Error(JSON.stringify(result.exceptionDetails))
  return result.result.value
}
let workerRequests
try {
  await call('Inspector.enable')
  await call('Network.enable')
  workerRequests = await recordRequests(devtools, target, requests)
  await call('Emulation.setDeviceMetricsOverride', { width: 1440, height: 1000, deviceScaleFactor: 1, mobile: false })
  await call('Page.navigate', { url })
  for (let i = 0; i < 120; i++) {
    let ready = false
    try { ready = await evaluate('crossOriginIsolated && document.body?.innerText.includes("Natural Number Game")') }
    catch (error) { if (!/execution context|context was destroyed/i.test(error.message)) throw error }
    if (ready) break
    await new Promise(r => setTimeout(r, 500))
    if (i === 119) throw Error('Catalog did not load')
  }
  const games = await evaluate('fetch("/api/games").then(r=>r.json()).then(gs=>gs.map(g=>g.owner+"/"+g.repo))')
  assert.deepEqual([...games].sort(), [...new Set(cases.map(c => c.game))].sort())
  // Each tile links its title first. A description can link to a different game
  // with the same hash as that game's title, including on a different origin.
  const tileLinks = `[...document.querySelectorAll('[data-group] article')]
    .map(article => article.querySelector('a[href]')).filter(Boolean)`
  const hashes = await evaluate(`${tileLinks}.map(a => {
    const target = new URL(a.href)
    return target.origin === location.origin ? target.hash.toLowerCase() : target.href
  })`)
  assert.deepEqual(hashes.sort(), games.map(g => '#/g/' + g.toLowerCase()).sort(), 'Catalog tile links')
  const placement = await evaluate(`fetch('/api/games').then(r=>r.json()).then(games=>games.map(g=>{
    const hash='#/g/'+(g.owner+'/'+g.repo).toLowerCase();
    const tile=${tileLinks}.find(a=>new URL(a.href).hash.toLowerCase()===hash);
    const panel=tile?.closest('[data-group]');
    const grid=tile?.closest('article')?.parentElement;
    return {game:g.repo,expected:g.group,actual:panel?.dataset.group,
      columns:grid && getComputedStyle(grid).gridTemplateColumns.split(' ').length};
  }))`)
  for (const game of placement) {
    assert.equal(game.actual, game.expected, 'Catalog group: ' + game.game)
    assert.equal(game.columns, 2, 'Desktop columns: ' + game.game)
  }
  // The covers as the interface rendered them: bundle files of this page's release, not /api/ routes
  const images = await evaluate(`(async()=>{
    const games=await fetch('/api/games').then(r=>r.json());
    const manifest=await fetch(new URL('runtime.json',document.baseURI),{cache:'no-cache'}).then(r=>r.json());
    return Promise.all(games.map(async g=>{
      if(!g.tile?.image)throw Error('Missing game cover: '+g.repo);
      const hash='#/g/'+(g.owner+'/'+g.repo).toLowerCase();
      const tile=${tileLinks}.find(a=>new URL(a.href).hash.toLowerCase()===hash)?.closest('article');
      const rendered=tile?[...tile.querySelectorAll('img')]:[];
      if(rendered.length!==1)throw Error(rendered.length+' cover images in the tile of '+g.repo);
      const image=rendered[0];await image.decode();
      const dir=manifest.games.find(m=>m.owner===g.owner&&m.repo===g.repo).dir;
      const expected=new URL('content/'+dir+'/.lake/gamedata/'+g.tile.image,document.baseURI);
      expected.searchParams.set('v',manifest.contentVersion);
      return {game:g.repo,width:image.naturalWidth,src:image.currentSrc,expected:expected.href};
    }));
  })()`)
  for (const image of images) {
    assert.ok(image.width > 0, 'Cover not decoded: ' + image.game)
    assert.equal(image.src, image.expected, 'Cover URL: ' + image.game)
  }
  // Keep one instance while replaying a game's levels, as the real UI does.
  // This also exercises document reuse without paying engine startup per case.
  const grouped = Map.groupBy(selected, c => c.game)
  for (const [game, gameCases] of grouped) {
    const id = await evaluate(`fetch('/api/lean/start/'+${JSON.stringify(game)},{method:'POST'}).then(r=>r.json()).then(r=>r.id)`)
    const worlds = new Set()
    try {
      for (const { game: _, ...input } of gameCases) {
        const negativeChecks = !worlds.has(input.world)
        // References cover every level. Exercise invalid proofs at each world's
        // boundary; repeated hover payloads needlessly dominate a full replay.
        input.hovers = worlds.size === 0
        worlds.add(input.world)
        const result = await evaluate(`(async()=>{
          const check=async input=>{
            const r=await fetch('/api/lean/instances/'+${JSON.stringify(id)}+'/check',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(input)});
            const body=await r.json();if(!r.ok)throw Error(body.error);return body;
          };
          const input=${JSON.stringify(input)};
          return {${negativeChecks ? "empty:await check({...input,hovers:false,tactics:[]}),wrong:await check({...input,hovers:false,tactics:['exact browser_missing_name']})," : ''}solved:await check(input)};
        })()`)
        if (negativeChecks) {
          assert.equal(result.empty.completed, false, game + ' empty')
          assert.ok(result.empty.steps.some(s => s.goals?.length), game + ' goals')
          assert.equal(result.wrong.completed, false, game + ' wrong')
          assert.ok(result.wrong.steps.some(s => s.diagnostics.some(d => d.severity === 1)), game + ' error')
        }
        assert.equal(result.solved.completed, true, game + ': ' + JSON.stringify(result.solved))
        console.log(`${game}: ${input.world}/${input.level} completed reference passed${negativeChecks ? '; goals and wrong proof checked' : ''}.`)
      }
      const { game: _, ...first } = gameCases[0]
      const revisited = await evaluate(`fetch('/api/lean/instances/'+${JSON.stringify(id)}+'/check',{
        method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify(${JSON.stringify({ ...first, hovers: false })})
      }).then(r=>r.json())`)
      assert.equal(revisited.completed, true, game + ' first-level revisit')
      console.log(`${game}: first-level revisit passed.`)
    } finally {
      await evaluate(`fetch('/api/lean/instances/'+${JSON.stringify(id)},{method:'DELETE'})`)
    }
  }
  // first every worker's setup, whose requests may still arrive
  assert.deepEqual(await workerRequests.failures(), [], 'Some workers could not be observed')
  assert.deepEqual(requests.filter(r => /^https?:/.test(r) && new URL(r).origin !== new URL(url).origin), [])
  console.log(`All ${selected.length} reference cases across ${grouped.size} selected games passed with local files only.`)
} finally {
  workerRequests?.close()
  socket.close()
  for (const p of pending.values()) { clearTimeout(p.timer); p.reject(Error('Test ended')) }
  await fetch(`${devtools}/json/close/${target.id}`)
}
