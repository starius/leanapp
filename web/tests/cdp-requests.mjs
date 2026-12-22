// Records the URLs that a page's workers request. Lean's worker, its library, transport and
// pthread workers and the service worker are CDP targets of their own, whose requests the page's
// Network domain does not report. The tests record the page's own requests themselves, and start
// this on about:blank before they navigate to the bundle, so that no worker starts unobserved.
const ATTACH = { autoAttach: true, waitForDebuggerOnStart: true, flatten: true }
// The browser target attaches service and shared workers, which page auto-attach does not include.
const BROWSER_ATTACH = { ...ATTACH, filter: [{ type: 'service_worker' }, { type: 'shared_worker' }, { exclude: true }] }

export async function recordRequests(devtools, target, requests) {
  const sockets = [], failures = new Map(), detached = new Set()
  async function client(address) {
    const socket = new WebSocket(address)
    await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = reject })
    sockets.push(socket)
    let id = 0
    const pending = new Map()
    const send = (method, params = {}, sessionId) => new Promise((resolve, reject) => {
      const n = ++id
      pending.set(n, { resolve, reject, method })
      socket.send(JSON.stringify({ id: n, method, params, sessionId }))
    })
    const c = { send }
    socket.onmessage = ({ data }) => {
      const m = JSON.parse(data)
      if (m.id && pending.has(m.id)) {
        const p = pending.get(m.id); pending.delete(m.id)
        if (m.error) p.reject(Error(`${p.method}: ${m.error.message}`)); else p.resolve(m.result)
      } else if (m.method === 'Network.requestWillBeSent') requests.push(m.params.request.url)
      else if (m.method === 'Target.attachedToTarget') watch(c, m.params.sessionId, m.params.waitingForDebugger, m.params.targetInfo)
      else if (m.method === 'Target.detachedFromTarget') detached.add(m.params.sessionId)
    }
    socket.onclose = () => { for (const p of pending.values()) p.reject(Error('Browser debugging connection closed')); pending.clear() }
    return c
  }
  // Network first, then the worker's own workers; only then may a paused worker run, so that its
  // first requests are recorded too.
  async function watch(c, sessionId, waiting, info) {
    try {
      await c.send('Network.enable', {}, sessionId)
      await c.send('Target.setAutoAttach', ATTACH, sessionId)
    } catch (error) { failures.set(sessionId, `${info?.type} ${info?.url}: ${error.message}`) }
    finally { if (waiting) c.send('Runtime.runIfWaitingForDebugger', {}, sessionId).catch(() => {}) }
  }
  const page = await client(target.webSocketDebuggerUrl)
  await page.send('Target.setAutoAttach', ATTACH)
  const { webSocketDebuggerUrl } = await fetch(`${devtools}/json/version`).then(r => r.json())
  const browser = await client(webSocketDebuggerUrl)
  await browser.send('Target.setAutoAttach', BROWSER_ATTACH)
  return {
    /** Workers whose requests could not be observed, unless they ended meanwhile. */
    failures: () => [...failures].filter(([session]) => !detached.has(session)).map(([, message]) => message),
    close() { for (const socket of sockets) socket.close() },
  }
}
