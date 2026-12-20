import { BrowserEngine } from './engine.mjs'
import { gameFor, staticPath, safePath } from './paths.mjs'

export function installApi(base, manifest) {
  const fetchFile = window.fetch.bind(window)
  const engine = new BrowserEngine(base, manifest)
  const instances = new Map()
  const json = (body, status = 200) => new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })
  async function readText(path) {
    const response = await fetchFile(new URL('content/' + safePath(path), base))
    if (!response.ok) throw new Error(`Missing bundled content: ${path}`)
    return response.text()
  }
  async function readJSON(path) { return JSON.parse(await readText(path)) }
  window.fetch = async (resource, init) => {
    const request = new Request(resource, init)
    const url = new URL(request.url)
    if (url.origin !== location.origin || !url.pathname.startsWith('/api/')) return fetchFile(request)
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
        const path = staticPath(manifest, url.pathname)
        if (path) return fetchFile(new URL(path, base))
      }
      if (p[1] === 'lean') {
        if (p[2] === 'start' && request.method === 'POST') {
          const game = gameFor(manifest, p[3], p[4])
          if (!game) return json({ error: 'Game not found' }, 404)
          engine.stop(); instances.clear()
          const instance = { id: crypto.randomUUID(), status: 'running', phase: 'idle', exitCode: null, startedAt: new Date().toISOString(), game }
          instances.set(instance.id, instance)
          return json({ ...instance, game: undefined }, 201)
        }
        if (p[2] === 'unblock') return new Response(null, { status: 204 })
        if (p[2] === 'instances' && p[3] === 'count') return json(instances.size)
        const instance = instances.get(p[3])
        if (!instance) return json({ error: 'Instance not found' }, 404)
        if (p[4] === 'check' && request.method === 'POST') {
          const input = await request.json()
          if (instances.get(instance.id) !== instance) return json({ error: 'Instance not found' }, 404)
          instance.phase = engine.worker ? 'checking' : 'loading'
          try { return json(await engine.check(instance.game, input, readJSON, readText)) }
          finally { instance.phase = 'idle' }
        }
        if (request.method === 'DELETE' || p[4] === 'stop') {
          engine.stop(); instances.delete(instance.id)
          return json({ id: instance.id, status: 'exited' })
        }
        if (p[4] === 'keepalive' || p[4] === 'prepare') return new Response(null, { status: 204 })
        if (request.method === 'GET') return json({ ...instance, game: undefined })
      }
      return json({ error: 'Not found' }, 404)
    } catch (error) { return json({ error: error.message }, 500) }
  }
  window.addEventListener('pagehide', () => engine.stop())
}
