// How far the libraries are unpacked, once after installing the app or for a game's own libraries.
// The console has a place of its own for that (console/src/main.js).
import { pageTexts } from './strings.mjs'

let box = null
export function showPreparing({ done, total }) {
  if (done >= total) { hidePreparing(); return }
  if (!box) {
    box = document.createElement('div')
    box.setAttribute('role', 'status')
    box.style.cssText = 'position:fixed;top:0;left:0;right:0;z-index:2147483647;padding:8px 16px 10px;' +
      'background:#1f2937;color:white;font:14px system-ui,sans-serif;pointer-events:none'
    const bar = document.createElement('progress')
    bar.style.cssText = 'display:block;width:100%;margin-top:6px'
    box.append(document.createElement('span'), bar)
    document.body.append(box)
  }
  const [text, bar] = box.children
  text.textContent = `${pageTexts().preparing} ${Math.floor(100 * done / total)} %`
  bar.max = total; bar.value = done
}
export function hidePreparing() { box?.remove(); box = null }
