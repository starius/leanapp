import { pageTexts } from './strings.mjs'

// Match the Android bridge's tap-to-copy targets without intercepting controls or
// the text selection a desktop user made.
const controls = 'button, a, input, textarea, select, label, [contenteditable], [role=button], [role=tab], [role=menuitem]'

export function copyUnit(node) {
  let element = node?.nodeType === 1 ? node : node?.parentElement
  if (!element || element.closest(controls)) return null
  for (; element && element !== document.body; element = element.parentElement) {
    if (/^(CODE|PRE|KBD|SAMP)$/.test(element.tagName)) return element
    const style = getComputedStyle(element)
    if (!/mono/i.test(style.fontFamily)) return null
    if (style.whiteSpace.startsWith('pre') || !style.display.startsWith('inline')) return element
  }
  return null
}

/** Copies `text`; whether that worked */
export async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text)
    return true
  } catch {
    // Older browsers and restricted clipboard permissions may still allow the
    // browser's copy command during this click. Restore focus and selection after it.
    const active = document.activeElement
    const caret = typeof active?.selectionStart === 'number'
      ? [active.selectionStart, active.selectionEnd, active.selectionDirection] : null
    const selection = getSelection()
    const ranges = selection ? Array.from({ length: selection.rangeCount }, (_, i) => selection.getRangeAt(i).cloneRange()) : []
    const input = document.createElement('textarea')
    input.value = text
    input.style.cssText = 'position:fixed;left:-10000px;top:0;opacity:0'
    document.body.append(input)
    try {
      input.focus({ preventScroll: true }); input.select()
      return document.execCommand('copy')
    } finally {
      input.remove()
      active?.focus({ preventScroll: true })
      if (caret) active.setSelectionRange(...caret)
      if (selection) {
        selection.removeAllRanges()
        for (const range of ranges) selection.addRange(range)
      }
    }
  }
}

let notice, noticeTimeout

/** Shows the brief "Copied" notice, in the page's language */
export function showCopied() {
  if (!notice) {
    const style = document.createElement('style')
    style.textContent = '.lean-offline-copy-notice{position:fixed;bottom:24px;left:50%;transform:translateX(-50%);z-index:2147483647;' +
      'padding:8px 14px;border-radius:6px;background:#1f2937;color:white;font:14px system-ui,sans-serif;' +
      'box-shadow:0 2px 10px #0003;pointer-events:none}.lean-offline-copy-notice[hidden]{display:none}'
    document.head.append(style)
    notice = document.createElement('output')
    notice.className = 'lean-offline-copy-notice'
    notice.setAttribute('role', 'status')
    notice.setAttribute('aria-live', 'polite')
    notice.hidden = true
    document.body.append(notice)
  }
  notice.textContent = pageTexts().copied
  notice.hidden = false
  clearTimeout(noticeTimeout)
  noticeTimeout = setTimeout(() => { notice.hidden = true; notice.textContent = '' }, 1500)
}

export function installTapToCopy() {
  const style = document.createElement('style')
  style.textContent = '.lean-offline-copied{outline:2px solid currentColor;outline-offset:1px;border-radius:3px}'
  document.head.append(style)
  document.addEventListener('click', async event => {
    if (event.defaultPrevented || event.button !== 0) return
    const selection = getSelection()
    if (selection && !selection.isCollapsed) return
    const unit = copyUnit(event.target)
    const text = unit?.innerText.trim()
    if (!text) return
    try {
      if (!await copyText(text)) return
      showCopied()
      unit.classList.add('lean-offline-copied')
      setTimeout(() => unit.classList.remove('lean-offline-copied'), 400)
    } catch (error) { console.warn('Could not copy text', error) }
  })
}
