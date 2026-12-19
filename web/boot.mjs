import { isolate } from './runtime/isolation.mjs'
import { installApi } from './runtime/api.mjs'
import { installTapToCopy } from './runtime/clipboard.mjs'
const base = new URL('./', import.meta.url)
const status = document.getElementById('boot-status')
try {
  if (await isolate(base)) {
    const response = await fetch(new URL('runtime.json', base))
    if (!response.ok) throw new Error('The standalone bundle is incomplete: runtime.json is missing.')
    const manifest = await response.json()
    installApi(base, manifest)
    installTapToCopy()
    if (manifest.hasDocs) {
      const docs = await fetch(new URL('docs/offline-docs.json', base)).then(r => r.json())
      document.addEventListener('click', event => {
        const anchor = event.target.closest?.('a[href]')
        const path = anchor && docs.links[anchor.href]?.at
        if (path) anchor.href = new URL('docs/' + path.replace(/^\.\//, ''), base).href
      })
    }
    const script = document.createElement('script')
    script.type = 'module'; script.src = new URL(manifest.clientEntry, base)
    script.onerror = () => { status.hidden = false; status.textContent = 'Could not load the bundled interface.' }
    document.head.append(script)
    status.hidden = true
  }
} catch (error) { status.textContent = error.message }
