export function safePath(path) {
  const parts = path.split('/')
  if (parts.some(p => !p || p === '.' || p === '..' || /[\\\0]/.test(p))) throw new Error('Invalid content path')
  return parts.join('/')
}
export function gameFor(manifest, owner, repo) {
  return manifest.games.find(g => g.owner.toLowerCase() === owner.toLowerCase() && g.repo.toLowerCase() === repo.toLowerCase())
}
/**
 * A mutable bundle file's URL, with the bundle's content version (runtime.json), so that a host's
 * HTTP cache cannot serve a copy from another release.
 */
export function bundleUrl(manifest, base, path) {
  const url = new URL(path, base)
  if (manifest.contentVersion) url.searchParams.set('v', manifest.contentVersion)
  return url
}
/**
 * The bundle URL of a static API route (a game's image), versioned from `manifest`, the page's
 * own; null for other routes. The page builds image URLs with it, so that they keep its release
 * even when the service worker restarts with a newer manifest.
 */
export function staticUrl(manifest, base, url) {
  try {
    const path = staticPath(manifest, new URL(url, base).pathname)
    return path && bundleUrl(manifest, base, path).href
  } catch { return null }
}
/** Maps static lean4game API routes to files in the packaged content tree. */
export function staticPath(manifest, pathname) {
  const p = pathname.split('/').filter(Boolean).map(decodeURIComponent)
  if (p[0] !== 'api') return null
  if (p[1] === 'notices') return 'notices.txt'
  if (p[1] === 'credits') return 'credits.json'
  if (!['data', 'i18n'].includes(p[1])) return null
  const game = gameFor(manifest, p[2] || '', p[3] || '')
  if (!game) return null
  if (p[1] === 'i18n' && p.length === 5) return `content/${safePath(game.dir)}/.i18n/${safePath(p[4])}/Game.json`
  const prefix = `content/${safePath(game.dir)}/.lake/gamedata/`
  const rest = p.slice(4)
  if (rest.length === 1 && ['game', 'inventory'].includes(rest[0])) return prefix + rest[0] + '.json'
  if (rest[0] === 'level' && rest.length === 3) return prefix + safePath(`level__${rest[1]}__${rest[2]}.json`)
  if (rest[0] === 'doc' && rest.length === 3) return prefix + safePath(`doc__${rest[1].toLowerCase()}__${rest[2]}.json`)
  if (rest[0] === 'images' && rest.length > 1) return prefix + safePath(rest.join('/'))
  return null
}
