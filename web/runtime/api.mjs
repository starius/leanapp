import { BrowserEngine } from './engine.mjs'
import { clearSession, savedSession } from './console.mjs'
import { bundleUrl, gameFor, staticPath, safePath } from './paths.mjs'

const NO_SESSION = { commands: [] }

export function installApi(base, manifest) {
  const fetchFile = window.fetch.bind(window)
  const engine = new BrowserEngine(base, manifest)
  const instances = new Map()
  const json = (body, status = 200) => new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })
  async function readText(path) {
    const response = await fetchFile(bundleUrl(manifest, base, 'content/' + safePath(path)))
    if (!response.ok) throw new Error(`Missing bundled content: ${path}`)
    return response.text()
  }
  async function readJSON(path) { return JSON.parse(await readText(path)) }
  window.fetch = async (resource, init) => {
    const request = new Request(resource, init)
    const url = new URL(request.url)
    // not by the origin, which is "null" for the iPhone app's own addresses
    if (url.protocol !== location.protocol || url.host !== location.host || !url.pathname.startsWith('/api/')) return fetchFile(request)
    try {
      const p = url.pathname.split('/').filter(Boolean).map(decodeURIComponent)
      if (request.method === 'GET') {
        if (p[1] === 'games') return json(await Promise.all(manifest.games.map(async g => {
          const data = await readJSON(`${g.dir}/.lake/gamedata/game.json`)
          return { owner: g.owner, repo: g.repo, featured: true, group: g.group, tile: data.tile, settings: data.settings }
        })))
        if (p[1] === 'config') return json({ announcements: [] })
        if (p[1] === 'load') return json({ memory: 0, cpu: 0 })
        if (p[1] === 'data' && p[4] === 'game' && p.length === 5) {
          const game = gameFor(manifest, p[2], p[3])
          if (!game) return json({ error: 'Game not found' }, 404)
          return json({ ...await readJSON(`${game.dir}/.lake/gamedata/game.json`), credits: game.credits && { ...game.credits, title: game.title } })
        }
        // the console's session, for the progress file (as Android's ApiRouter)
        if (p[1] === 'console' && p.length === 2) return json(savedSession() ?? NO_SESSION)
        const path = staticPath(manifest, url.pathname)
        if (path) return fetchFile(bundleUrl(manifest, base, path))
      }
      if (request.method === 'POST' && p[1] === 'console' && p[2] === 'clear') {
        clearSession()
        return json(NO_SESSION)
      }
      if (p[1] === 'lean') {
        if (p[2] === 'start' && request.method === 'POST') {
          const game = gameFor(manifest, p[3], p[4])
          if (!game) return json({ error: 'Game not found' }, 404)
          engine.stop(); instances.clear()
          const instance = { id: crypto.randomUUID(), status: 'running', phase: 'idle', exitCode: null, startedAt: new Date().toISOString(), game }
          instances.set(instance.id, instance)
          return json({ ...instance, game: undefined, checks: undefined }, 201)
        }
        if (p[2] === 'unblock') return new Response(null, { status: 204 })
        if (p[2] === 'instances' && p[3] === 'count') return json(instances.size)
        const instance = instances.get(p[3])
        if (!instance) return json({ error: 'Instance not found' }, 404)
        if (p[4] === 'check' && request.method === 'POST') {
          const input = await request.json()
          if (instances.get(instance.id) !== instance) return json({ error: 'Instance not found' }, 404)
          // the phase stays busy until the last of the instance's checks has answered
          instance.checks = (instance.checks ?? 0) + 1
          instance.phase = engine.worker ? 'checking' : 'loading'
          try { return json(await engine.check(instance.game, input, readJSON, readText)) }
          catch (error) {
            // as Android's ApiRouter: an ended instance is unknown (404, the client starts a new
            // one), and a superseded or stopped check is 409 (not shown)
            if (instances.get(instance.id) !== instance) return json({ error: 'Instance not found' }, 404)
            if (error.status) return json({ error: error.message }, error.status)
            throw error
          } finally { if (--instance.checks === 0) instance.phase = 'idle' }
        }
        if (request.method === 'DELETE' || p[4] === 'stop') {
          engine.stop(); instances.delete(instance.id)
          return json({ id: instance.id, status: 'exited' })
        }
        if (p[4] === 'keepalive' || p[4] === 'prepare') return new Response(null, { status: 204 })
        if (request.method === 'GET') return json({ ...instance, game: undefined, checks: undefined })
      }
      return json({ error: 'Not found' }, 404)
    } catch (error) { return json({ error: error.message }, 500) }
  }
  // A hidden page keeps no Lean running. Its instances end too: a check that was interrupted, and
  // the first one after the page is restored, answer 404, so the client starts a new instance and
  // checks the proof again.
  window.addEventListener('pagehide', () => { engine.stop(); instances.clear() })
}
