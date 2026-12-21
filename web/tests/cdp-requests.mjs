// Records the URLs that a page's workers request. Lean's worker, its library, transport and
// pthread workers and the service worker are CDP targets of their own, whose requests the page's
// Network domain does not report. The tests record the page's own requests themselves.
const ATTACH = { autoAttach: true, waitForDebuggerOnStart: true, flatten: true }

export async function recordRequests(devtools, target, bundleUrl, requests) {
  const sockets = []
  async function client(address) {
    const socket = new WebSocket(address)
    await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = reject })
    sockets.push(socket)
    let id = 0
    const pending = new Map()
    const send = (method, params = {}, sessionId) => new Promise((resolve, reject) => {
      const n = ++id
      pending.set(n, { resolve, reject })
      socket.send(JSON.stringify({ id: n, method, params, sessionId }))
    })
    const c = { send, onEvent: () => {} }
    socket.onmessage = ({ data }) => {
      const m = JSON.parse(data)
      if (m.id && pending.has(m.id)) {
        const p = pending.get(m.id); pending.delete(m.id)
        if (m.error) p.reject(Error(m.error.message)); else p.resolve(m.result)
      } else if (m.method === 'Network.requestWillBeSent') requests.push(m.params.request.url)
      else if (m.method === 'Target.attachedToTarget') watch(c, m.params.sessionId, m.params.waitingForDebugger)
      else c.onEvent(m)
    }
    socket.onclose = () => { for (const p of pending.values()) p.reject(Error('Browser debugging connection closed')); pending.clear() }
    return c
  }
  // Network first, then the worker's own workers; only then may a paused worker run, so that its
  // first requests are recorded too.
  async function watch(c, sessionId, waiting) {
    try {
      await c.send('Network.enable', {}, sessionId)
      await c.send('Target.setAutoAttach', ATTACH, sessionId)
    } catch { /* the worker may have ended already */ }
    finally { if (waiting) c.send('Runtime.runIfWaitingForDebugger', {}, sessionId).catch(() => {}) }
  }
  const page = await client(target.webSocketDebuggerUrl)
  await page.send('Target.setAutoAttach', ATTACH)
  // A page's auto-attach does not include the service worker that controls it; the browser target
  // reports it. Requests that it makes before it is attached are missed.
  const { webSocketDebuggerUrl } = await fetch(`${devtools}/json/version`).then(r => r.json())
  const browser = await client(webSocketDebuggerUrl)
  const origin = new URL(bundleUrl).origin, attached = new Set()
  browser.onEvent = ({ method, params }) => {
    const info = params?.targetInfo
    if (!['Target.targetCreated', 'Target.targetInfoChanged'].includes(method) || attached.has(info.targetId)) return
    if (!['service_worker', 'shared_worker'].includes(info.type) || !info.url.startsWith(origin + '/')) return
    attached.add(info.targetId)
    browser.send('Target.attachToTarget', { targetId: info.targetId, flatten: true }).catch(() => attached.delete(info.targetId))
  }
  await browser.send('Target.setDiscoverTargets', { discover: true })
  return { close() { for (const socket of sockets) socket.close() } }
}
