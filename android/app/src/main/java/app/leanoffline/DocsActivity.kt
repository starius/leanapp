package app.leanoffline

import android.annotation.SuppressLint
import android.app.Activity
import android.content.ActivityNotFoundException
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.text.TextUtils
import android.util.Log
import android.view.ViewGroup
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebView
import android.webkit.WebViewClient
import java.io.ByteArrayInputStream
import java.io.IOException

/**
 * The Mathlib documentation the games link to (docgen/build_docs.py: doc-gen4's pages of the
 * modules of those declarations and tactics), from the assets `docs/` at
 * https://appassets.androidplatform.net/mathlib4_docs/ (see [DocsPaths]). A screen of its own,
 * so that the level behind it, and its Lean, stay as they are. Its WebView has no bridge to the
 * app and no file access, and gets only the documentation's files: a page that is not included
 * gets a page saying so, with a link to the online documentation; other links open in the
 * browser.
 */
class DocsActivity : Activity() {
    private var webView: WebView? = null

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        onBack(::back)
        setupSystemBars()
        val start = intent.getStringExtra(EXTRA_URL)?.takeIf { isLocal(Uri.parse(it)) }
        if (start == null) {
            finish()
            return
        }
        val wv = WebView(this)
        webView = wv
        wv.settings.apply {
            javaScriptEnabled = true // the documentation's navigation, search and MathJax
            domStorageEnabled = true // its settings and its cached search index
            allowFileAccess = false
            allowContentAccess = false
            setSupportMultipleWindows(false)
            textZoom = 100
        }
        wv.webViewClient = object : WebViewClient() {
            override fun shouldInterceptRequest(view: WebView, request: WebResourceRequest): WebResourceResponse =
                serve(request.url)

            // The address's target once more when the page is complete and its fonts are there:
            // the long pages reflow after the first scroll, which can leave it elsewhere.
            override fun onPageFinished(view: WebView, url: String?) {
                view.evaluateJavascript(SCROLL_TO_TARGET, null)
            }

            override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                val url = request.url
                if (isLocal(url)) return false
                // other links (the online documentation, sources, articles) open elsewhere
                try {
                    startActivity(Intent(Intent.ACTION_VIEW, url))
                } catch (_: ActivityNotFoundException) {}
                return true
            }
        }
        wv.layoutParams = ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT)
        setContentView(edgeToEdge(wv))
        wv.loadUrl(start)
    }

    private fun isLocal(url: Uri) =
        url.scheme == "https" && url.host == MainActivity.HOST && url.port == -1 && url.userInfo == null &&
            (url.encodedPath ?: "").let { it == "/mathlib4_docs" || it.startsWith("/mathlib4_docs/") }

    private fun serve(url: Uri): WebResourceResponse {
        // the WebView asks for the site's icon by itself; the documentation has one
        if (url.scheme == "https" && url.host == MainActivity.HOST && url.path == "/favicon.ico") {
            return response(200, "image/svg+xml", assets.open("docs/favicon.svg"))
        }
        if (!isLocal(url)) {
            // nothing may leave the device
            Log.w(TAG, "blocked request to $url")
            return response(403, "text/plain", ByteArrayInputStream(ByteArray(0)))
        }
        val path = url.path ?: ""
        val asset = DocsPaths.asset(path)
        // doc-gen4's page for a name it does not have (find/ goes there) is the app's own
        if (asset == null || asset == "docs/404.html") return missing(path)
        return try {
            response(200, DocsPaths.mimeType(asset), assets.open(asset))
        } catch (_: IOException) {
            if (DocsPaths.isPage(asset)) missing(path) else response(404, "text/plain", ByteArrayInputStream(ByteArray(0)))
        }
    }

    /**
     * The page for one that is not in the app: what it is, and a link to it online. Its script
     * reads the name or the anchor from the address, which the request does not have.
     */
    private fun missing(path: String): WebResourceResponse {
        val rel = path.removePrefix("/mathlib4_docs").removePrefix("/")
        fun t(id: Int) = TextUtils.htmlEncode(getString(id))
        val html = """<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>${t(R.string.docs_missing_title)}</title>
<style>
body { font-family: sans-serif; margin: 24px; line-height: 1.5; color: #222; background: #fff }
code { font-family: monospace; word-break: break-all }
a.button { display: inline-block; padding: 10px 16px; border-radius: 4px; background: #1070b0; color: #fff; text-decoration: none }
@media (prefers-color-scheme: dark) { body { color: #ddd; background: #1e1e1e } }
</style></head>
<body><h1>${t(R.string.docs_missing_title)}</h1>
<p><code id="what"></code></p>
<p>${t(R.string.docs_missing_text)}</p>
<p><a class="button" id="online" href="${DocsPaths.ONLINE}/">${t(R.string.docs_open_online)}</a></p>
<script>
const online = ${org.json.JSONObject.quote(DocsPaths.ONLINE + "/")}, rel = ${org.json.JSONObject.quote(rel)}
const hash = decodeURIComponent(location.hash.slice(1))
const notFound = rel === '404.html'
document.getElementById('what').textContent = notFound ? hash : rel.replace(/\.html$/, '').split('/').join('.') + (hash ? ' — ' + hash : '')
document.getElementById('online').href = notFound
  ? online + 'find/?pattern=' + encodeURIComponent(hash) + '#doc'
  : online + rel + location.search + location.hash
</script></body></html>
"""
        return response(404, "text/html", ByteArrayInputStream(html.toByteArray(Charsets.UTF_8)))
    }

    private fun response(status: Int, mime: String, body: java.io.InputStream): WebResourceResponse {
        val textual = mime.startsWith("text/") || mime.contains("json") || mime.contains("javascript")
        val reason = when (status) { 200 -> "OK"; 403 -> "Forbidden"; else -> "Not Found" }
        return WebResourceResponse(mime, if (textual) "utf-8" else null, status, reason, emptyMap(), body)
    }

    @Deprecated("Deprecated in Java")
    override fun onBackPressed() = back()

    /** The page before this one, or the level that is behind the documentation */
    private fun back() {
        val wv = webView
        if (wv != null && wv.canGoBack()) wv.goBack() else finish()
    }

    override fun onDestroy() {
        webView?.destroy()
        super.onDestroy()
    }

    companion object {
        private const val TAG = "LeanOfflineDocs"
        /** the page to open: an app URL of the documentation, see [DocsPaths.localUrl] */
        const val EXTRA_URL = "url"
        private const val SCROLL_TO_TARGET = """(() => {
  const go = () => { try { const e = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1)))
    if (e) e.scrollIntoView() } catch (e) {} }
  go(); document.fonts.ready.then(go) })()"""
    }
}
