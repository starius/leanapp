// Records the URLs that a page's workers request. Lean's worker, its library, transport and
// pthread workers and the service worker are CDP targets of their own, whose requests the page's
// Network domain does not report. The tests record the page's own requests themselves, and start
// this on about:blank before they navigate to the bundle, so that no worker starts unobserved.
// Page auto-attach can also include service workers. Route service/shared workers exclusively
// through the browser connection: pausing the same target on both connections can deadlock
// Network.enable until its timeout, leaving the first requests unobserved.
const ATTACH = {
  autoAttach: true, waitForDebuggerOnStart: true, flatten: true,
  filter: [{ type: 'service_worker', exclude: true }, { type: 'shared_worker', exclude: true }, {}],
}
const BROWSER_ATTACH = { ...ATTACH, filter: [{ type: 'service_worker' }, { type: 'shared_worker' }, { exclude: true }] }

// A command that has no answer by then fails, so that failures() never waits for good.
const COMMAND_TIMEOUT = 15000

export async function recordRequests(devtools, target, requests, { timeout = COMMAND_TIMEOUT } = {}) {
  const sockets = [], failures = [], detached = new Set(), setups = new Set()
  let closing = false
  async function client(address) {
    const socket = new WebSocket(address)
    sockets.push(socket)
    await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = () => reject(Error(`Cannot connect to ${address}`)) })
    let id = 0
    const pending = new Map()
    const send = (method, params = {}, sessionId) => new Promise((resolve, reject) => {
      const n = ++id
      const timer = setTimeout(() => settle(n, Error(`${method}: no answer within ${timeout} ms`)), timeout)
      pending.set(n, { resolve, reject, method, sessionId, timer })
      socket.send(JSON.stringify({ id: n, method, params, sessionId }))
    })
    function settle(n, error, result) {
      const p = pending.get(n)
      if (!p) return
      pending.delete(n); clearTimeout(p.timer)
      if (error) p.reject(error); else p.resolve(result)
    }
    const c = { send }
    socket.onmessage = ({ data }) => {
      const m = JSON.parse(data)
      if (m.id && pending.has(m.id)) settle(m.id, m.error && Error(`${pending.get(m.id).method}: ${m.error.message}`), m.result)
      else if (m.method === 'Network.requestWillBeSent') requests.push(m.params.request.url)
      else if (m.method === 'Target.attachedToTarget') {
        const setup = watch(c, m.params.sessionId, m.params.waitingForDebugger, m.params.targetInfo)
        setups.add(setup); setup.finally(() => setups.delete(setup))
      } else if (m.method === 'Target.detachedFromTarget') {
        // a detached session never answers its commands
        detached.add(m.params.sessionId)
        for (const [n, p] of pending) if (p.sessionId === m.params.sessionId) settle(n, Error(`${p.method}: the worker ended`))
      }
    }
    // requests after an unexpected close would go unrecorded
    socket.onclose = () => {
      if (!closing) failures.push(`DevTools connection to ${address} closed`)
      for (const n of [...pending.keys()]) settle(n, Error('Browser debugging connection closed'))
    }
    return c
  }
  // Network first, then the worker's own workers; only then may a paused worker run, so that its
  // first requests are recorded too.
  async function watch(c, sessionId, waiting, info) {
    const worker = `${info?.type} ${info?.url}`
    try {
      await c.send('Network.enable', {}, sessionId)
      await c.send('Target.setAutoAttach', ATTACH, sessionId)
    } catch (error) {
      // A paused worker that ended meanwhile never ran. Any other ran, or runs, unobserved.
      if (!(waiting && detached.has(sessionId))) failures.push(`${worker}: ${error.message}`)
    }
    if (!waiting || detached.has(sessionId)) return
    // a worker that stays paused would hang the test elsewhere
    try { await c.send('Runtime.runIfWaitingForDebugger', {}, sessionId) }
    catch (error) { if (!detached.has(sessionId)) failures.push(`${worker}: ${error.message}`) }
  }
  function close() {
    closing = true
    for (const socket of sockets) socket.close()
  }
  try {
    const page = await client(target.webSocketDebuggerUrl)
    await page.send('Target.setAutoAttach', ATTACH)
    const { webSocketDebuggerUrl } = await fetch(`${devtools}/json/version`).then(r => r.json())
    const browser = await client(webSocketDebuggerUrl)
    await browser.send('Target.setAutoAttach', BROWSER_ATTACH)
  } catch (error) { close(); throw error }
  return {
    /** Gaps in the recording, once every attached worker's setup has finished. */
    async failures() {
      while (setups.size) await Promise.allSettled([...setups])
      return [...failures]
    },
    close,
  }
}
