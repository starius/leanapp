import test from 'node:test'
import assert from 'node:assert/strict'
import { recordRequests } from './cdp-requests.mjs'

// A scripted DevTools endpoint: one page with a nested dedicated worker, and a service worker.
test('worker and service-worker requests are recorded, and paused workers resume after Network.enable', async () => {
  const sent = [], sockets = {}
  globalThis.WebSocket = class {
    constructor(address) { this.address = address; sockets[address] = this; queueMicrotask(() => this.onopen()) }
    send(data) {
      const m = JSON.parse(data); sent.push({ ...m, address: this.address })
      queueMicrotask(() => {
        this.onmessage({ data: JSON.stringify({ id: m.id, result: m.method === 'Target.attachToTarget' ? { sessionId: 'sw' } : {} }) })
        if (m.method === 'Target.attachToTarget') this.event('Target.attachedToTarget', { sessionId: 'sw', waitingForDebugger: false })
        if (m.method === 'Target.setDiscoverTargets') {
          this.event('Target.targetCreated', { targetInfo: { targetId: 'other', type: 'service_worker', url: 'https://elsewhere.example/sw.js' } })
          this.event('Target.targetCreated', { targetInfo: { targetId: 'own', type: 'service_worker', url: 'http://localhost:8000/nested/service-worker.mjs' } })
        }
      })
    }
    event(method, params, sessionId) { this.onmessage({ data: JSON.stringify({ method, params, sessionId }) }) }
    close() { this.closed = true; this.onclose?.() }
  }
  globalThis.fetch = async () => ({ json: async () => ({ webSocketDebuggerUrl: 'ws://browser' }) })
  const requests = []
  const recorder = await recordRequests('http://localhost:9222', { webSocketDebuggerUrl: 'ws://page' }, 'http://localhost:8000/nested/', requests)
  const page = sockets['ws://page'], browser = sockets['ws://browser']
  page.event('Target.attachedToTarget', { sessionId: 'lean', waitingForDebugger: true })
  await new Promise(r => setTimeout(r, 10))
  page.event('Target.attachedToTarget', { sessionId: 'pthread', waitingForDebugger: true }, 'lean')
  page.event('Network.requestWillBeSent', { request: { url: 'http://localhost:8000/nested/packs/a.pack.gz' } }, 'lean')
  browser.event('Network.requestWillBeSent', { request: { url: 'http://localhost:8000/nested/runtime.json' } }, 'sw')
  await new Promise(r => setTimeout(r, 10))
  const methods = session => sent.filter(m => m.sessionId === session).map(m => m.method)
  for (const session of ['lean', 'pthread']) assert.deepEqual(methods(session), ['Network.enable', 'Target.setAutoAttach', 'Runtime.runIfWaitingForDebugger'])
  assert.deepEqual(methods('sw'), ['Network.enable', 'Target.setAutoAttach'])
  assert.deepEqual(sent.filter(m => m.method === 'Target.attachToTarget').map(m => m.params.targetId), ['own'])
  assert.ok(sent.filter(m => m.method === 'Target.setAutoAttach').every(m => m.params.flatten && m.params.waitForDebuggerOnStart))
  assert.deepEqual(requests, ['http://localhost:8000/nested/packs/a.pack.gz', 'http://localhost:8000/nested/runtime.json'])
  recorder.close()
  assert.ok(page.closed && browser.closed)
})
