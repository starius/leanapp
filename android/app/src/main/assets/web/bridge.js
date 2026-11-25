// Injected first into the lean4game client page (see MainActivity.serveIndex).
//
// The WebView cannot hand POST bodies to the app (shouldInterceptRequest only sees
// URL and headers), so non-GET calls to /api/* go through the `LeanBridge` message
// channel instead. GET requests and static files are served by request interception.
// Also turns `<a download href="blob:...">` clicks (save export) into a file-save dialog.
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
})()
