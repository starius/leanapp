import { isolate } from './runtime/isolation.mjs'
import { installConsole } from './runtime/console.mjs'
const base = new URL('./', import.meta.url)
try {
  if (await isolate(base)) {
    const response = await fetch(new URL('runtime.json', base))
    if (!response.ok) throw new Error('The standalone bundle is incomplete.')
    installConsole(base, await response.json())
    const script = document.createElement('script')
    script.src = new URL('console/console.js', base)
    document.body.append(script)
  }
} catch (error) {
  const status = document.getElementById('status')
  status.hidden = false; status.textContent = error.message
}
