// Injected first into the lean4game client page (see MainActivity.serveIndex).
//
// The WebView cannot hand POST bodies to the app (shouldInterceptRequest only sees
// URL and headers), so non-GET calls to /api/* go through the `LeanBridge` message
// channel instead. GET requests and static files are served by request interception.
// Also turns `<a download href="blob:...">` clicks (save export) into a file-save dialog.
// Tapping monospaced text copies it to the clipboard (below).
;(function () {
  'use strict'
  if (window.__leanOfflineBridge) return
  window.__leanOfflineBridge = true
  var bridge = window.LeanBridge
  if (!bridge) {
    console.error('LeanBridge is not available')
    return
  }

  var pending = new Map()
  var nextId = 1
  bridge.onmessage = function (event) {
    var msg
    try {
      msg = JSON.parse(event.data)
    } catch (e) {
      return
    }
    var p = pending.get(msg.id)
    if (!p) return
    pending.delete(msg.id)
    if (msg.error) {
      p.reject(new TypeError(msg.error))
      return
    }
    var noBody = msg.status === 204 || msg.status === 205 || msg.status === 304
    p.resolve(
      new Response(noBody ? null : msg.body, {
        status: msg.status,
        headers: { 'Content-Type': msg.contentType || 'application/json' },
      }),
    )
  }

  var originalFetch = window.fetch.bind(window)
  window.fetch = function (input, init) {
    var request
    try {
      request = new Request(input, init)
    } catch (e) {
      return originalFetch(input, init)
    }
    var url = new URL(request.url, location.href)
    var method = request.method.toUpperCase()
    if (
      url.origin !== location.origin ||
      url.pathname.indexOf('/api/') !== 0 ||
      method === 'GET' ||
      method === 'HEAD'
    ) {
      return originalFetch(input, init)
    }
    var signal = request.signal
    return request.text().then(function (body) {
      return new Promise(function (resolve, reject) {
        var abortError = function () {
          return new DOMException('The operation was aborted.', 'AbortError')
        }
        if (signal && signal.aborted) {
          reject(abortError())
          return
        }
        var id = nextId++
        pending.set(id, { resolve: resolve, reject: reject })
        if (signal) {
          signal.addEventListener('abort', function () {
            if (pending.delete(id)) reject(abortError())
          })
        }
        bridge.postMessage(
          JSON.stringify({
            type: 'fetch',
            id: id,
            method: method,
            path: url.pathname + url.search,
            body: body,
          }),
        )
      })
    })
  }

  // Save files: the client creates a blob URL, clicks a download link and revokes the
  // URL right away, so read it synchronously before it disappears.
  var originalClick = HTMLAnchorElement.prototype.click
  HTMLAnchorElement.prototype.click = function () {
    var href = this.href || ''
    if (this.hasAttribute('download') && /^(blob|data):/.test(href)) {
      try {
        var xhr = new XMLHttpRequest()
        xhr.open('GET', href, false)
        xhr.overrideMimeType('text/plain; charset=utf-8')
        xhr.send()
        bridge.postMessage(
          JSON.stringify({
            type: 'download',
            name: this.getAttribute('download') || 'download.json',
            mime: 'application/json',
            data: xhr.responseText,
          }),
        )
        return
      } catch (e) {
        console.error('download failed', e)
      }
    }
    return originalClick.call(this)
  }

  // Tapping monospaced text copies it (selecting it by hand is hard on a phone): `code` in
  // texts, a goal's expression, a line of hypotheses, a command. The unit is the code element,
  // or else the nearest block or preformatted element of the monospaced text. Buttons, links,
  // inputs and tabs keep their own function; so does a selection the player made.
  var NOT_COPIED = 'button, a, input, textarea, select, label, [contenteditable], ' +
    '[role=button], [role=tab], [role=menuitem]'
  function copyUnit(node) {
    var el = node && node.nodeType === 1 ? node : node && node.parentElement
    if (!el || el.closest(NOT_COPIED)) return null
    for (; el && el !== document.body; el = el.parentElement) {
      if (/^(CODE|PRE|KBD|SAMP)$/.test(el.tagName)) return el
      var style = getComputedStyle(el)
      if (!/mono/i.test(style.fontFamily)) return null
      if (style.whiteSpace.indexOf('pre') === 0 || !/^inline/.test(style.display)) return el
    }
    return null
  }
  var css = document.createElement('style')
  css.textContent = '.lean-offline-copied { outline: 2px solid currentColor; outline-offset: 1px; ' +
    'border-radius: 3px }\n' +
    // The page's panels (the page, a panel's body, the proof, the chat, the inventory) scroll
    // only vertically: long lines wrap, and hints and messages scroll sideways in their own
    // boxes. Otherwise anything a bit too wide lets a sideways drag pull the panel off the screen.
    'main.overflow-y-auto, .min-h-0.flex-1.overflow-y-auto, .h-full.overflow-y-auto ' +
    '{ overflow-x: hidden }\n' +
    'html, body { overflow-x: hidden; overscroll-behavior-x: none }'
  document.documentElement.appendChild(css)
  document.addEventListener('click', function (event) {
    var selection = window.getSelection()
    if (selection && !selection.isCollapsed) return
    var unit = copyUnit(event.target)
    var text = unit ? unit.innerText.trim() : ''
    if (!text) return
    bridge.postMessage(JSON.stringify({ type: 'copy', text: text }))
    unit.classList.add('lean-offline-copied')
    setTimeout(function () { unit.classList.remove('lean-offline-copied') }, 400)
  })
})()
