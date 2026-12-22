// Launch Chromium with --remote-debugging-port=9222, then pass the static bundle URL.
import assert from 'node:assert/strict'
import { recordRequests } from './cdp-requests.mjs'
const url = process.argv[2] && new URL('console/index.html', process.argv[2]).href
if (!url) throw new Error('usage: node web/tests/browser-console.mjs http://localhost:8000/')
const devtools = process.env.LEAN_BROWSER_DEBUG_URL || 'http://localhost:9222'
// about:blank first: the bundle is opened once the page's and its workers' requests are recorded
const target = await fetch(`${devtools}/json/new?about:blank`, { method: 'PUT' }).then(r => r.json())
const socket = new WebSocket(target.webSocketDebuggerUrl)
await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = reject })
let nextId = 0
const pending = new Map(), requests = []
socket.onmessage = ({ data }) => {
  const message = JSON.parse(data)
  if (message.method === 'Network.requestWillBeSent') requests.push(message.params.request.url)
  if (message.id) {
    const p = pending.get(message.id)
    if (!p) return
    pending.delete(message.id); clearTimeout(p.timer)
    if (message.error) p.reject(new Error(message.error.message))
    else p.resolve(message.result)
  }
}
function call(method, params = {}) {
  const id = ++nextId
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => { pending.delete(id); reject(new Error(`Timed out: ${method}`)) }, 600000)
    pending.set(id, { resolve, reject, timer }); socket.send(JSON.stringify({ id, method, params }))
  })
}
async function evaluate(expression) {
  const result = await call('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true })
  if (result.exceptionDetails) throw new Error(JSON.stringify(result.exceptionDetails))
  return result.result.value
}
async function waitFor(expression, description, limit = 120000) {
  const end = Date.now() + limit
  while (Date.now() < end) {
    try { if (await evaluate(expression)) return }
    catch (error) {
      if (!/execution context|context was destroyed/i.test(error.message)) throw error
    }
    await new Promise(r => setTimeout(r, 100))
  }
  throw new Error('Timed out: ' + description + ': ' + await evaluate('document.body.innerText'))
}
const state = 'JSON.parse(localStorage.getItem("lean-offline-desktop-console-v1")||"{}")'
async function run(text) {
  await evaluate(`document.getElementById('input').value=${JSON.stringify(text)};document.getElementById('input').dispatchEvent(new Event('input',{bubbles:true}));document.getElementById('run').click()`)
  await waitFor(`!${state}.busy && ((${state}.commands?.at(-1)?.text===${JSON.stringify(text)} && ${state}.commands?.at(-1)?.checked) || ${state}.error)`, 'console command')
  const result = await evaluate(state)
  assert.equal(result.error, null, JSON.stringify(result.error))
  return result
}
let workerRequests
try {
  await call('Page.enable')
  await call('Network.enable')
  workerRequests = await recordRequests(devtools, target, requests)
  await call('Emulation.setDeviceMetricsOverride', { width: 1440, height: 1000, deviceScaleFactor: 1, mobile: false })
  await call('Page.navigate', { url })
  await waitFor('window.LeanBridge && document.getElementById("run").textContent', 'console interface')
  await evaluate(`window.LeanBridge.postMessage(JSON.stringify({type:'console',action:'reset',id:-1}))`)
  let result = await run('#eval 2 + 2')
  assert.ok(result.commands.at(-1).answer.some(m => m.text === '4'))
  await run('def browserValue : Nat := 40')
  result = await run('#eval browserValue + 2')
  assert.ok(result.commands.at(-1).answer.some(m => m.text === '42'))
  await evaluate('document.getElementById("menu-undo").click()')
  await waitFor(`!${state}.busy && ${state}.commands.length===2`, 'Undo')
  result = await run('#eval browserValue + 3')
  assert.ok(result.commands.at(-1).answer.some(m => m.text === '43'))
  // Stop a running command; it must return to the draft.
  const slow = '#eval do\n  IO.sleep 10000\n  pure (99 : Nat)'
  await evaluate(`document.getElementById('input').value=${JSON.stringify(slow)};document.getElementById('input').dispatchEvent(new Event('input',{bubbles:true}));document.getElementById('run').click()`)
  await waitFor(`${state}.busy==='run' && ${state}.commands.at(-1).text===${JSON.stringify(slow)}`, 'command started')
  await evaluate('document.getElementById("menu-stop").click()')
  result = await evaluate(state)
  assert.equal(result.phase, 'stopped'); assert.equal(result.draft, slow)
  assert.equal(result.commands.length, 3)
  // Reload must restore the session without creating an engine or replaying code.
  await evaluate('window.consoleBeforeReload=true')
  await call('Page.reload')
  await waitFor('typeof window.consoleBeforeReload==="undefined" && window.LeanBridge && document.getElementById("run").textContent', 'restored console')
  result = await evaluate(state)
  assert.equal(result.waiting, true); assert.equal(result.commands[0].checked, false)
  assert.equal(result.phase, 'off'); assert.equal(result.busy, null)
  await evaluate('document.getElementById("continue").click()')
  await waitFor(`!${state}.busy && ${state}.commands.every(c=>c.checked)`, 'saved session Continue')
  result = await evaluate(state)
  assert.equal(result.error, null)
  assert.ok(result.commands.at(-1).answer.some(m => m.text === '43'))
  assert.equal(result.phase, 'ready'); assert.equal(result.waiting, false)
  // first every worker's setup, whose requests may still arrive
  assert.deepEqual(await workerRequests.failures(), [], 'Some workers could not be observed')
  const external = requests.filter(request => /^https?:/.test(request) && new URL(request).origin !== new URL(url).origin)
  assert.deepEqual(external, [])
  console.log('Real browser console: evaluation, definitions across commands, Undo, Stop, reload and explicit Continue passed.')
} finally {
  workerRequests?.close()
  socket.close()
  for (const p of pending.values()) { clearTimeout(p.timer); p.reject(new Error('Test ended')) }
  await fetch(`${devtools}/json/close/${target.id}`)
}
