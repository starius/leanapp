import test from 'node:test'
import assert from 'node:assert/strict'
import { recordRequests } from './cdp-requests.mjs'

// A scripted DevTools endpoint: `failing` sessions reject Network.enable, `slow` ones answer late,
// and a method in `refuse` fails at the top level.
function endpoint({ failing = [], slow = [], refuse = [] } = {}) {
  const sent = [], sockets = {}
  globalThis.WebSocket = class {
    constructor(address) { this.address = address; sockets[address] = this; queueMicrotask(() => this.onopen()) }
    send(data) {
      const m = JSON.parse(data); sent.push({ ...m, address: this.address })
      const answer = () => {
        if (this.closed) return
        if ((failing.includes(m.sessionId) && m.method === 'Network.enable') || (!m.sessionId && refuse.includes(this.address + ' ' + m.method)))
          this.onmessage({ data: JSON.stringify({ id: m.id, error: { message: 'No session' } }) })
        else this.onmessage({ data: JSON.stringify({ id: m.id, result: {} }) })
      }
      if (slow.includes(m.sessionId)) setTimeout(answer, 30); else queueMicrotask(answer)
    }
    event(method, params, sessionId) { this.onmessage({ data: JSON.stringify({ method, params, sessionId }) }) }
    close() { if (this.closed) return; this.closed = true; this.onclose?.() }
  }
  globalThis.fetch = async () => ({ json: async () => ({ webSocketDebuggerUrl: 'ws://browser' }) })
  return { sent, sockets, methods: session => sent.filter(m => m.sessionId === session).map(m => m.method) }
}
const tick = () => new Promise(r => setTimeout(r, 10))
const attach = (socket, sessionId, url, parent) =>
  socket.event('Target.attachedToTarget', { sessionId, waitingForDebugger: true, targetInfo: { type: 'worker', url } }, parent)

test('worker and service-worker requests are recorded from their start', async () => {
  const { sent, sockets, methods } = endpoint()
  const requests = []
  const recorder = await recordRequests('http://localhost:9222', { webSocketDebuggerUrl: 'ws://page' }, requests)
  const page = sockets['ws://page'], browser = sockets['ws://browser']
  const autoAttach = sent.filter(m => m.method === 'Target.setAutoAttach' && !m.sessionId)
  assert.deepEqual(autoAttach.map(m => m.address), ['ws://page', 'ws://browser'])
  assert.ok(autoAttach.every(m => m.params.flatten && m.params.waitForDebuggerOnStart))
  assert.deepEqual(autoAttach[1].params.filter, [{ type: 'service_worker' }, { type: 'shared_worker' }, { exclude: true }])
  attach(page, 'lean', 'lean-worker.js')
  browser.event('Target.attachedToTarget', { sessionId: 'sw', waitingForDebugger: true, targetInfo: { type: 'service_worker', url: 'service-worker.mjs' } })
  await tick()
  attach(page, 'pthread', 'lean.js', 'lean')
  page.event('Network.requestWillBeSent', { request: { url: 'http://localhost:8000/nested/packs/a.pack.gz' } }, 'lean')
  browser.event('Network.requestWillBeSent', { request: { url: 'http://localhost:8000/nested/runtime.json' } }, 'sw')
  await tick()
  for (const session of ['lean', 'pthread', 'sw']) assert.deepEqual(methods(session), ['Network.enable', 'Target.setAutoAttach', 'Runtime.runIfWaitingForDebugger'])
  assert.deepEqual(requests, ['http://localhost:8000/nested/packs/a.pack.gz', 'http://localhost:8000/nested/runtime.json'])
  assert.deepEqual(await recorder.failures(), [])
  recorder.close()
  assert.ok(page.closed && browser.closed)
  assert.deepEqual(await recorder.failures(), [], 'closing the recorder is no failure')
})

test('gaps in the recording are reported, also after the worker ended', async () => {
  const { sockets, methods } = endpoint({ failing: ['ended', 'broken', 'ran'] })
  const recorder = await recordRequests('http://localhost:9222', { webSocketDebuggerUrl: 'ws://page' }, [])
  const page = sockets['ws://page']
  // paused and gone before Network.enable failed: it never ran
  attach(page, 'ended', 'a.js'); page.event('Target.detachedFromTarget', { sessionId: 'ended' })
  attach(page, 'broken', 'b.js')
  attach(page, 'ran', 'c.js')
  await tick()
  // resumed unobserved, then ended: the gap stays
  page.event('Target.detachedFromTarget', { sessionId: 'ran' })
  assert.deepEqual(await recorder.failures(), ['worker b.js: Network.enable: No session', 'worker c.js: Network.enable: No session'])
  assert.deepEqual(methods('broken'), ['Network.enable', 'Runtime.runIfWaitingForDebugger'], 'a failed worker still runs')
  assert.deepEqual(methods('ended'), ['Network.enable'])
  // an unexpected close, with no command pending
  sockets['ws://browser'].close()
  assert.match((await recorder.failures()).at(-1), /connection to ws:\/\/browser closed/)
  recorder.close()
})

test('failures() waits for the setup of every attached worker', async () => {
  const { sockets, methods } = endpoint({ slow: ['slow'] })
  const recorder = await recordRequests('http://localhost:9222', { webSocketDebuggerUrl: 'ws://page' }, [])
  attach(sockets['ws://page'], 'slow', 'slow.js')
  assert.deepEqual(await recorder.failures(), [])
  assert.deepEqual(methods('slow'), ['Network.enable', 'Target.setAutoAttach', 'Runtime.runIfWaitingForDebugger'])
  recorder.close()
})

test('a failed start closes every connection', async () => {
  const { sockets } = endpoint({ refuse: ['ws://browser Target.setAutoAttach'] })
  await assert.rejects(recordRequests('http://localhost:9222', { webSocketDebuggerUrl: 'ws://page' }, []), /setAutoAttach/)
  assert.ok(sockets['ws://page'].closed && sockets['ws://browser'].closed)
})
