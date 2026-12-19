// Generate cases with catalog-cases.py, then test the complete packaged catalog.
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
const [url, casesPath] = process.argv.slice(2)
if (!casesPath) throw Error('usage: node web/tests/browser-catalog.mjs BUNDLE_URL CASES.json [--game=OWNER/REPO]')
const cases = JSON.parse(await readFile(casesPath, 'utf8'))
const gameFilter = process.argv.find(arg => arg.startsWith('--game='))?.slice(7)
const selected = gameFilter ? cases.filter(c => c.game === gameFilter) : cases
assert.ok(selected.length, 'No reference case for ' + gameFilter)
const devtools = process.env.LEAN_BROWSER_DEBUG_URL || 'http://localhost:9222'
const target = await fetch(`${devtools}/json/new?${encodeURIComponent(url)}`, { method: 'PUT' }).then(r => r.json())
const socket = new WebSocket(target.webSocketDebuggerUrl)
await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = reject })
let nextId = 0
const pending = new Map(), requests = []
socket.onmessage = ({ data }) => {
  const m = JSON.parse(data)
  if (m.method === 'Network.requestWillBeSent') requests.push(m.params.request.url)
  if (m.id && pending.has(m.id)) {
    const p = pending.get(m.id); pending.delete(m.id); clearTimeout(p.timer)
    if (m.error) p.reject(Error(m.error.message)); else p.resolve(m.result)
  }
}
function call(method, params = {}) {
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
try {
  await call('Network.enable')
  await call('Emulation.setDeviceMetricsOverride', { width: 1440, height: 1000, deviceScaleFactor: 1, mobile: false })
  for (let i = 0; i < 120; i++) {
    let ready = false
    try { ready = await evaluate('crossOriginIsolated && document.body.innerText.includes("Natural Number Game")') }
    catch (error) { if (!/execution context|context was destroyed/i.test(error.message)) throw error }
    if (ready) break
    await new Promise(r => setTimeout(r, 500))
    if (i === 119) throw Error('Catalog did not load')
  }
  const games = await evaluate('fetch("/api/games").then(r=>r.json()).then(gs=>gs.map(g=>g.owner+"/"+g.repo))')
  assert.deepEqual([...games].sort(), cases.map(c => c.game).sort())
  const hashes = await evaluate('[...document.links].map(a=>new URL(a.href).hash.toLowerCase())')
  for (const game of games) assert.ok(hashes.includes('#/g/' + game.toLowerCase()), 'Missing catalog tile: ' + game)
  const images = await evaluate(`(async()=>{
    const games=await fetch('/api/games').then(r=>r.json());
    return Promise.all(games.filter(g=>g.tile.image).map(async g=>{
      const image=new Image();image.src='/api/data/'+g.owner+'/'+g.repo+'/'+g.tile.image;
      await image.decode();return {game:g.repo,width:image.naturalWidth};
    }));
  })()`)
  assert.ok(images.every(i => i.width > 0))
  for (const { game, ...input } of selected) {
    const result = await evaluate(`(async()=>{
      const start=await fetch('/api/lean/start/'+${JSON.stringify(game)},{method:'POST'}).then(r=>r.json());
      const check=async input=>{
        const r=await fetch('/api/lean/instances/'+start.id+'/check',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(input)});
        const body=await r.json();if(!r.ok)throw Error(body.error);return body;
      };
      try {
        const input=${JSON.stringify(input)};
        return {empty:await check({...input,tactics:[]}),wrong:await check({...input,tactics:['exact browser_missing_name']}),solved:await check(input)};
      } finally {await fetch('/api/lean/instances/'+start.id,{method:'DELETE'})}
    })()`)
    assert.equal(result.empty.completed, false, game + ' empty')
    assert.ok(result.empty.steps.some(s => s.goals?.length), game + ' goals')
    assert.equal(result.wrong.completed, false, game + ' wrong')
    assert.ok(result.wrong.steps.some(s => s.diagnostics.some(d => d.severity === 1)), game + ' error')
    assert.equal(result.solved.completed, true, game + ': ' + JSON.stringify(result.solved))
    console.log(`${game}: ${input.world}/${input.level} goals, wrong proof, completed reference passed.`)
  }
  assert.deepEqual(requests.filter(r => /^https?:/.test(r) && new URL(r).origin !== new URL(url).origin), [])
  console.log(`All ${selected.length} selected games passed with local files only.`)
} finally {
  socket.close()
  for (const p of pending.values()) { clearTimeout(p.timer); p.reject(Error('Test ended')) }
  await fetch(`${devtools}/json/close/${target.id}`)
}
