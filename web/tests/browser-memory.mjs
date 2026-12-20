// Use a dedicated Chromium instance; measures a real proof and its workers.
import assert from 'node:assert/strict'
import { readFile, writeFile } from 'node:fs/promises'
const [url, reportPath] = process.argv.slice(2)
if (!reportPath) throw Error('usage: node web/tests/browser-memory.mjs BUNDLE_URL REPORT.json [--restarts=3] [--cold-cache] [--case-file=CASE.json]')
const caseFile = process.argv.find(a => a.startsWith('--case-file='))?.slice('--case-file='.length)
const { game: selectedGame, ...proofInput } = caseFile
  ? JSON.parse(await readFile(caseFile, 'utf8'))
  : { game: 'leanprover-community/nng4', world: 'Tutorial', level: 1, tactics: ['rfl'], hovers: true }
assert.ok(typeof selectedGame === 'string' && Array.isArray(proofInput.tactics))
const restarts = Number(process.argv.find(a => a.startsWith('--restarts='))?.split('=')[1] || 1)
assert.ok(Number.isInteger(restarts) && restarts > 0)
const devtools = process.env.LEAN_BROWSER_DEBUG_URL || 'http://localhost:9222'
const target = await fetch(`${devtools}/json/new?${encodeURIComponent(url)}`, { method: 'PUT' }).then(r => r.json())
async function connect(address) {
  const socket = new WebSocket(address)
  await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = reject })
  let id = 0
  const pending = new Map(), sessions = new Set()
  socket.onmessage = ({ data }) => {
    const m = JSON.parse(data)
    if (m.id && pending.has(m.id)) {
      const p = pending.get(m.id); pending.delete(m.id); clearTimeout(p.timer)
      if (m.error) p.reject(Error(m.error.message)); else p.resolve(m.result)
    } else if (m.method === 'Target.attachedToTarget') {
      sessions.add(m.params.sessionId)
      call('Target.setAutoAttach', { autoAttach: true, waitForDebuggerOnStart: false, flatten: true }, m.params.sessionId).catch(() => {})
    } else if (m.method === 'Target.detachedFromTarget') sessions.delete(m.params.sessionId)
  }
  function call(method, params = {}, sessionId, timeout = 600000) {
    const n = ++id
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => { pending.delete(n); reject(Error(`Timed out: ${method}`)) }, timeout)
      pending.set(n, { resolve, reject, timer }); socket.send(JSON.stringify({ id: n, method, params, sessionId }))
    })
  }
  return { call, sessions, close() {
    socket.close()
    for (const p of pending.values()) { clearTimeout(p.timer); p.reject(Error('Connection closed')) }
    pending.clear()
  } }
}
const page = await connect(target.webSocketDebuggerUrl)
let browser
async function evaluate(expression) {
  const result = await page.call('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true })
  if (result.exceptionDetails) throw Error(JSON.stringify(result.exceptionDetails))
  return result.result.value
}
async function rendererMemory() {
  const { processInfo } = await browser.call('SystemInfo.getProcessInfo')
  const renderers = []
  for (const process of processInfo.filter(p => p.type === 'renderer')) {
    try {
      const status = await readFile(`/proc/${process.id}/smaps_rollup`, 'utf8')
      const memory = Object.fromEntries([...status.matchAll(/^(Rss|Pss|Private_Dirty|Private_Clean):\s+(\d+) kB/gm)].map(m => [m[1], Number(m[2]) * 1024]))
      renderers.push({ pid: process.id, ...memory })
    } catch { /* RSS is optional on non-Linux hosts. */ }
  }
  return renderers
}
const largestRss = renderers => renderers.length ? Math.max(...renderers.map(p => p.Rss)) : null
try {
  await page.call('Target.setAutoAttach', { autoAttach: true, waitForDebuggerOnStart: false, flatten: true })
  for (let i = 0; i < 120; i++) {
    let ready = false
    try { ready = await evaluate('crossOriginIsolated && document.body.innerText.includes("Natural Number Game")') }
    catch (error) { if (!/execution context|context was destroyed/i.test(error.message)) throw error }
    if (ready) break
    await new Promise(r => setTimeout(r, 500))
    if (i === 119) throw Error('Catalog did not load')
  }
  if (process.argv.includes('--cold-cache')) await evaluate(`(async()=>{
    const root=await navigator.storage.getDirectory();
    try {await root.removeEntry('lean-library-cache-v1',{recursive:true})}
    catch(error){if(error.name!=='NotFoundError')throw error}
  })()`)
  const result = await evaluate(`(async()=>{
    const base=new URL('./',location.href);
    const {BrowserEngine}=await import(new URL('runtime/engine.mjs',base));
    const manifest=await fetch(new URL('runtime.json',base)).then(r=>r.json());
    const game=manifest.games.find(g=>(g.owner+'/'+g.repo).toLowerCase()===${JSON.stringify(selectedGame.toLowerCase())});
    if(!game)throw Error('Unknown game');
    const engine=window.memoryTestEngine=new BrowserEngine(base,manifest);
    const read=async p=>{const r=await fetch(new URL('content/'+p,base));if(!r.ok)throw Error(p);return r.text()};
    let result;const startupMs=[];
    for(let i=0;i<${restarts};i++) {
      engine.stop();
      const started=performance.now();
      result=await engine.check(game,${JSON.stringify(proofInput)},async p=>JSON.parse(await read(p)),read);
      startupMs.push(performance.now()-started);
      if(!result.completed)throw Error('Proof failed on engine start '+(i+1));
    }
    return {game:${JSON.stringify(selectedGame)},world:${JSON.stringify(proofInput.world)},level:${JSON.stringify(proofInput.level)},completed:result.completed,restarts:${restarts},startupMs};
  })()`)
  assert.equal(result.completed, true)
  const version = await fetch(devtools + '/json/version').then(r => r.json())
  browser = await connect(version.webSocketDebuggerUrl)
  await new Promise(r => setTimeout(r, 3000))
  const beforeGcRenderers = await rendererMemory()
  await page.call('HeapProfiler.collectGarbage')
  await new Promise(r => setTimeout(r, 3000))
  const workers = []
  await Promise.all([...page.sessions].map(async session => {
    try {
      const r = await page.call('Runtime.evaluate', { expression: `({
        wasmBytes:typeof wasmMemory==='undefined'?0:wasmMemory.buffer.byteLength,
        globalAliases:Object.keys(self).length,
        moduleAliases:typeof Module==='undefined'?0:Object.keys(Module).length,
        runningThreads:typeof PThread==='undefined'?0:PThread.runningWorkers?.length,
        idleThreads:typeof PThread==='undefined'?0:PThread.unusedWorkers?.length,
        libraries:self.leanWebLibraryStats,
        memfsBytes:typeof FS==='undefined'?0:(()=>{let n=0;function visit(x){
          if(x.contents instanceof Uint8Array)n+=x.contents.byteLength;
          else if(x.contents&&typeof x.contents==='object')for(const c of Object.values(x.contents))visit(c)
        }visit(FS.root);return n})()
      })`, returnByValue: true }, session, 2000)
      if (r.result?.value) workers.push(r.result.value)
    } catch { /* Active native threads cannot service DevTools evaluations. */ }
  }))
  const renderers = await rendererMemory()
  const report = { url, measuredAt: new Date().toISOString(), browser: version.Browser, result, workers, renderers,
    beforeGcRenderers, largestRendererRssBeforeGc: largestRss(beforeGcRenderers), largestRendererRss: largestRss(renderers) }
  await writeFile(reportPath, JSON.stringify(report, null, 2) + '\n')
  console.log(JSON.stringify(report, null, 2))
} finally {
  browser?.close(); page.close()
  await fetch(`${devtools}/json/close/${target.id}`)
}
