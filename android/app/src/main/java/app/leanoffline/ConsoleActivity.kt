package app.leanoffline

import android.annotation.SuppressLint
import android.app.Activity
import android.content.ActivityNotFoundException
import android.content.Intent
import android.content.res.Configuration
import android.graphics.Color
import android.net.Uri
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.util.Log
import android.view.View
import android.view.ViewGroup
import android.webkit.ConsoleMessage
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.webkit.JavaScriptReplyProxy
import androidx.webkit.WebViewCompat
import org.json.JSONObject
import java.io.ByteArrayInputStream
import java.io.IOException
import java.util.concurrent.Executors

/**
 * The Lean console's screen (IMPLEMENTATION.md, "Lean console"): the page `assets/console/` at
 * https://appassets.androidplatform.net/__app/console/, connected to the process's
 * [ConsoleEngine] through the `LeanBridge` message channel. The page asks (`console` messages:
 * run, undo, …) and gets the state after every change. A screen of its own, opened from the
 * client's menu, a level or a lesson of the course: the page behind it, and its Lean, stay as they
 * are, and closing the console returns to it. What to open is in the page's local storage, which
 * the app's pages share (console/src/sessions.js).
 */
class ConsoleActivity : Activity() {
    private var webView: WebView? = null
    private var engine: ConsoleEngine? = null
    private var started = false
    private val main = Handler(Looper.getMainLooper())
    /** the page that receives the state (the one that attached last) */
    private var reply: JavaScriptReplyProxy? = null
    private var listener: ((JSONObject) -> Unit)? = null

    private val dark: Boolean
        get() = (resources.configuration.uiMode and Configuration.UI_MODE_NIGHT_MASK) == Configuration.UI_MODE_NIGHT_YES

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        onBack(::back)
        setupSystemBars(dark)
        setContentView(View(this).apply { setBackgroundColor(background()) })
        // a process that Android restores into the console recovers and installs first
        prepareContent(ContentStore.get(this)) { startConsole() }
    }

    private fun background() = if (dark) DARK_BACKGROUND else Color.WHITE

    @SuppressLint("SetJavaScriptEnabled")
    private fun startConsole() {
        val e = ConsoleEngine.get(this)
        engine = e
        val wv = WebView(this)
        webView = wv
        wv.setBackgroundColor(background())
        wv.settings.apply {
            javaScriptEnabled = true
            domStorageEnabled = true // the client's language setting
            allowFileAccess = false
            allowContentAccess = false
            setSupportMultipleWindows(false)
            textZoom = 100
        }
        WebViewCompat.addWebMessageListener(wv, "LeanBridge", setOf(MainActivity.ORIGIN)) { _, message, origin, isMainFrame, proxy ->
            if (origin.toString() != MainActivity.ORIGIN || !isMainFrame) return@addWebMessageListener
            val msg = try { JSONObject(message.data ?: return@addWebMessageListener) } catch (_: Exception) { return@addWebMessageListener }
            onMessage(msg, proxy)
        }
        wv.webViewClient = object : WebViewClient() {
            override fun shouldInterceptRequest(view: WebView, request: WebResourceRequest): WebResourceResponse = serve(request.url)

            override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                val url = request.url
                if (isPage(url)) return false
                // links leaving the console (e.g. to Lean's documentation online) open elsewhere
                if (url.host != MainActivity.HOST) {
                    try {
                        startActivity(Intent(Intent.ACTION_VIEW, url))
                    } catch (_: ActivityNotFoundException) {}
                }
                return true
            }
        }
        wv.webChromeClient = object : WebChromeClient() {
            override fun onConsoleMessage(m: ConsoleMessage): Boolean {
                Log.i("LeanConsoleWeb", "${m.messageLevel()}: ${m.message()} (${m.sourceId()}:${m.lineNumber()})")
                return true
            }
        }
        wv.layoutParams = ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT)
        setContentView(edgeToEdge(wv, background()))
        val l: (JSONObject) -> Unit = { state ->
            val out = JSONObject().put("type", "state").put("state", state).toString()
            main.post { if (!isDestroyed) reply?.postMessage(out) }
        }
        listener = l
        e.setListener(l)
        if (!started && !isFinishing) {
            started = true
            // Lean starts once the page says with which session (`ready`, `open`)
            if (visible) io.execute { e.shown(start = false) }
        }
        wv.loadUrl("${MainActivity.ORIGIN}$PAGE")
    }

    @Deprecated("Deprecated in Java")
    override fun onBackPressed() = back()

    /** Closes what is open in the page, or the console: the lesson, level or page before it is behind it */
    private fun back() {
        webView?.pageBack { finish() } ?: finish()
    }

    private var visible = false
    /** the page has said which session it goes on with */
    @Volatile private var pageReady = false

    override fun onStart() {
        super.onStart()
        visible = true
        if (started) engine?.let { e ->
            listener?.let { e.setListener(it) }
            io.execute { e.shown(start = pageReady) }
        }
    }

    override fun onStop() {
        visible = false
        engine?.let { e -> io.execute { e.hidden() } }
        super.onStop()
    }

    private fun onMessage(msg: JSONObject, proxy: JavaScriptReplyProxy) {
        val e = engine ?: return
        val kind = msg.optString("type")
        // a closing page still saves its draft; anything else is for a screen that is there
        if ((isFinishing || isDestroyed) && kind != "console") return
        when (kind) {
            // the page loaded: it gets the state, now and after every change
            "attach" -> {
                reply = proxy
                io.execute {
                    val out = JSONObject().put("type", "state").put("state", e.state()).toString()
                    main.post { if (!isDestroyed) proxy.postMessage(out) }
                }
            }
            "console" -> {
                val id = msg.optInt("id")
                io.execute {
                    val out = JSONObject().put("type", "reply").put("id", id)
                    try {
                        when (val action = msg.optString("action")) {
                            "ready" -> { pageReady = true; e.ready() }
                            "open" -> { pageReady = true; e.open(msg.getJSONObject("session"), msg.optBoolean("run")) }
                            "run" -> e.run(msg.optString("text"))
                            "continue" -> e.continueSession()
                            "stop" -> e.stop()
                            "start" -> e.start()
                            "undo" -> e.undo()
                            "edit" -> out.put("text", e.edit())
                            "reset" -> e.reset()
                            "header" -> e.setHeader(msg.optString("text"), msg.optBoolean("keepGame", true))
                            "draft" -> e.setDraft(msg.optString("text"))
                            else -> throw ApiError(404, "unknown action $action")
                        }
                        out.put("ok", true)
                    } catch (x: ApiError) {
                        out.put("ok", false).put("status", x.status).put("error", x.message)
                    } catch (x: Exception) {
                        Log.e(TAG, "console request failed", x)
                        out.put("ok", false).put("status", 500).put("error", x.message ?: x.javaClass.simpleName)
                    }
                    main.post { if (!isDestroyed) proxy.postMessage(out.toString()) }
                }
            }
            "close" -> finish()
            "copy" -> {
                val text = msg.optString("text")
                val copied = try {
                    val clipboard = getSystemService(android.content.ClipboardManager::class.java)
                    clipboard?.setPrimaryClip(android.content.ClipData.newPlainText("Lean", text))
                    clipboard != null
                } catch (x: Exception) {
                    Log.w(TAG, "copy failed", x)
                    false
                }
                // Android 13 and later confirm copies themselves
                if (copied && android.os.Build.VERSION.SDK_INT < 33) {
                    android.widget.Toast.makeText(this, R.string.copied, android.widget.Toast.LENGTH_SHORT).show()
                }
                // the page outlines the copied text once it is confirmed
                proxy.postMessage(JSONObject().put("type", "reply").put("id", msg.optInt("id")).put("ok", copied).toString())
            }
            "export" -> {
                // application/octet-stream: the file keeps its name (a text type could get `.txt`)
                val intent = Intent(Intent.ACTION_CREATE_DOCUMENT).apply {
                    addCategory(Intent.CATEGORY_OPENABLE)
                    type = "application/octet-stream"
                    putExtra(Intent.EXTRA_TITLE, msg.optString("name", "Console.lean"))
                }
                try {
                    @Suppress("DEPRECATION")
                    startActivityForResult(intent, REQUEST_EXPORT)
                } catch (_: ActivityNotFoundException) {}
            }
        }
    }

    @Deprecated("startActivityForResult keeps the app free of extra dependencies")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        @Suppress("DEPRECATION")
        super.onActivityResult(requestCode, resultCode, data)
        val uri = data?.data
        if (requestCode != REQUEST_EXPORT || resultCode != RESULT_OK || uri == null) return
        val e = engine ?: return
        io.execute {
            try {
                contentResolver.openOutputStream(uri, "wt")?.use { it.write(e.export().toByteArray(Charsets.UTF_8)) }
            } catch (x: IOException) {
                Log.e(TAG, "export failed", x)
            }
        }
    }

    private fun isPage(url: Uri) =
        url.scheme == "https" && url.host == MainActivity.HOST && url.port == -1 &&
            (url.encodedPath ?: "").startsWith(PAGE)

    /** The page's files from `assets/console/`, JuliaMono from the documentation's; nothing else */
    private fun serve(url: Uri): WebResourceResponse {
        if (!isPage(url)) {
            if (url.host != MainActivity.HOST) Log.w(TAG, "blocked request to $url")
            return response(404, "text/plain", ByteArrayInputStream(ByteArray(0)))
        }
        val rel = Uri.decode(url.encodedPath ?: "").removePrefix(PAGE).ifEmpty { "index.html" }
        if (rel.contains("..") || rel.startsWith("/")) return response(404, "text/plain", ByteArrayInputStream(ByteArray(0)))
        val asset = if (rel == FONT) "docs/fonts/$FONT" else "console/$rel"
        return try {
            response(200, ApiRouter.mimeType(rel), assets.open(asset))
        } catch (_: IOException) {
            response(404, "text/plain", ByteArrayInputStream(ByteArray(0)))
        }
    }

    private fun response(status: Int, mime: String, body: java.io.InputStream): WebResourceResponse {
        val textual = mime.startsWith("text/") || mime.contains("json") || mime.contains("javascript")
        return WebResourceResponse(mime, if (textual) "utf-8" else null, status, if (status == 200) "OK" else "Not Found",
            mapOf("Cache-Control" to "no-cache"), body)
    }

    override fun onTrimMemory(level: Int) {
        super.onTrimMemory(level)
        @Suppress("DEPRECATION")
        if (level >= TRIM_MEMORY_BACKGROUND || level == TRIM_MEMORY_RUNNING_CRITICAL) engine?.let { e -> io.execute { e.trim() } }
    }

    override fun onDestroy() {
        listener?.let { l -> engine?.let { e -> io.execute { e.detach(l) } } }
        webView?.destroy()
        super.onDestroy()
    }

    companion object {
        private const val TAG = "LeanConsole"
        const val PAGE = "/__app/console/"
        private const val FONT = "JuliaMono-Regular.ttf"
        private const val REQUEST_EXPORT = 1
        /**
         * The console's requests, in order, off the main thread: one for the process, as the
         * engine is, so that a request the page sends while its screen closes (its draft) is
         * still handled
         */
        private val io = Executors.newSingleThreadExecutor()
        val DARK_BACKGROUND = Color.rgb(0x12, 0x12, 0x12)
    }
}
