// What the app's web view needs that a browser has: the clipboard, saving a file and a lasting
// storage. On every page, the course's too, before its own scripts.
import { post } from './native-worker.mjs'

// iOS may drop a web view's storage when the device is full: the app keeps a copy in a file, and
// puts it into an empty storage before the first page's scripts run (restoreScript in app/main.mm)
document.addEventListener('visibilitychange', () => {
  if (document.visibilityState === 'hidden' && localStorage.length) post({ type: 'keep-storage', text: JSON.stringify({ ...localStorage }) })
})

// A page that comes back from the memory of the "back" gesture has lost its Lean (each page ends
// its own when it is left)
addEventListener('pageshow', event => { if (event.persisted) location.reload() })

// the clipboard's API is only there for pages of https:// addresses
Object.defineProperty(navigator, 'clipboard', { configurable: true, value: {
  writeText: async text => { post({ type: 'copy', text: String(text) }) },
} })

// as well as this
if (!crypto.randomUUID) crypto.randomUUID = () => {
  const bytes = crypto.getRandomValues(new Uint8Array(16))
  bytes[6] = bytes[6] & 15 | 64; bytes[8] = bytes[8] & 63 | 128
  return [...bytes].map((b, i) => ([4, 6, 8, 10].includes(i) ? '-' : '') + b.toString(16).padStart(2, '0')).join('')
}

// The pages save a file by a click on a link to a blob, and may revoke its address right after
const blobs = new Map()
const createObjectURL = URL.createObjectURL.bind(URL)
URL.createObjectURL = object => {
  const url = createObjectURL(object)
  if (object instanceof Blob) blobs.set(url, object)
  return url
}
const revokeObjectURL = URL.revokeObjectURL.bind(URL)
URL.revokeObjectURL = url => { blobs.delete(url); revokeObjectURL(url) }
const click = HTMLAnchorElement.prototype.click
function save(link) {
  const blob = link.hasAttribute('download') && blobs.get(link.href)
  if (!blob) return false
  blob.text().then(text => post({ type: 'save', name: link.getAttribute('download') || 'lean-offline.txt', text }))
  return true
}
HTMLAnchorElement.prototype.click = function () { if (!save(this)) click.call(this) }
document.addEventListener('click', event => {
  const link = event.target.closest?.('a[download]')
  if (link && save(link)) event.preventDefault()
}, true)

// iOS replaces quotes and dashes while typing, and corrects words: not in Lean code
document.addEventListener('focusin', event => {
  const field = event.target
  if (!field.matches?.('input, textarea, [contenteditable]')) return
  for (const name of ['autocorrect', 'autocapitalize', 'autocomplete']) field.setAttribute(name, 'off')
  field.setAttribute('spellcheck', 'false')
}, true)

// the phone's layout scrolls only vertically (as Android's bridge.js)
const style = document.createElement('style')
style.textContent = 'main.overflow-y-auto, .min-h-0.flex-1.overflow-y-auto, .h-full.overflow-y-auto { overflow-x: hidden }' +
  'html, body { overflow-x: hidden; overscroll-behavior-x: none }'
document.head.append(style)
