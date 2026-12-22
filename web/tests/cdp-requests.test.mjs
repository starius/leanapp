import test from 'node:test'
import assert from 'node:assert/strict'
import { recordRequests } from './cdp-requests.mjs'

// A scripted DevTools endpoint: one page with a nested dedicated worker, and a service worker.
test('worker and service-worker requests are recorded from their start; failures are reported', async () => {
  const sent = [], sockets = {}
  const failing = new Set(['ended', 'broken'])
  globalThis.WebSocket = class {
    constructor(address) { this.address = address; sockets[address] = this; queueMicrotask(() => this.onopen()) }
    send(data) {
      const m = JSON.parse(data); sent.push({ ...m, address: this.address })
      queueMicrotask(() => {
        if (failing.has(m.sessionId) && m.method === 'Network.enable') this.onmessage({ data: JSON.stringify({ id: m.id, error: { message: 'No session' } }) })
        else this.onmessage({ data: JSON.stringify({ id: m.id, result: {} }) })
      })
    }
    event(method, params, sessionId) { this.onmessage({ data: JSON.stringify({ method, params, sessionId }) }) }
    close() { this.closed = true; this.onclose?.() }
  }
  globalThis.fetch = async () => ({ json: async () => ({ webSocketDebuggerUrl: 'ws://browser' }) })
  const requests = []
  const recorder = await recordRequests('http://localhost:9222', { webSocketDebuggerUrl: 'ws://page' }, requests)
  const page = sockets['ws://page'], browser = sockets['ws://browser']
  const autoAttach = sent.filter(m => m.method === 'Target.setAutoAttach' && !m.sessionId)
  assert.deepEqual(autoAttach.map(m => m.address), ['ws://page', 'ws://browser'])
  assert.ok(autoAttach.every(m => m.params.flatten && m.params.waitForDebuggerOnStart))
  assert.deepEqual(autoAttach[1].params.filter, [{ type: 'service_worker' }, { type: 'shared_worker' }, { exclude: true }])
  page.event('Target.attachedToTarget', { sessionId: 'lean', waitingForDebugger: true, targetInfo: { type: 'worker', url: 'lean-worker.js' } })
  browser.event('Target.attachedToTarget', { sessionId: 'sw', waitingForDebugger: true, targetInfo: { type: 'service_worker', url: 'service-worker.mjs' } })
  await new Promise(r => setTimeout(r, 10))
  page.event('Target.attachedToTarget', { sessionId: 'pthread', waitingForDebugger: true }, 'lean')
  page.event('Network.requestWillBeSent', { request: { url: 'http://localhost:8000/nested/packs/a.pack.gz' } }, 'lean')
  browser.event('Network.requestWillBeSent', { request: { url: 'http://localhost:8000/nested/runtime.json' } }, 'sw')
  await new Promise(r => setTimeout(r, 10))
  const methods = session => sent.filter(m => m.sessionId === session).map(m => m.method)
  for (const session of ['lean', 'pthread', 'sw']) assert.deepEqual(methods(session), ['Network.enable', 'Target.setAutoAttach', 'Runtime.runIfWaitingForDebugger'])
  assert.deepEqual(requests, ['http://localhost:8000/nested/packs/a.pack.gz', 'http://localhost:8000/nested/runtime.json'])
  // a worker that ended before Network.enable is no failure; one still running is
  assert.deepEqual(recorder.failures(), [])
  page.event('Target.attachedToTarget', { sessionId: 'ended', waitingForDebugger: true, targetInfo: { type: 'worker', url: 'a.js' } })
  page.event('Target.attachedToTarget', { sessionId: 'broken', waitingForDebugger: true, targetInfo: { type: 'worker', url: 'b.js' } })
  page.event('Target.detachedFromTarget', { sessionId: 'ended' })
  await new Promise(r => setTimeout(r, 10))
  assert.deepEqual(recorder.failures(), ['worker b.js: Network.enable: No session'])
  assert.deepEqual(methods('broken'), ['Network.enable', 'Runtime.runIfWaitingForDebugger'], 'a failed worker still runs')
  recorder.close()
  assert.ok(page.closed && browser.closed)
})
