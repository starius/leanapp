package app.leanoffline

import android.annotation.SuppressLint
import android.app.Activity
import android.app.AlertDialog
import android.content.ActivityNotFoundException
import android.content.Intent
import android.graphics.Color
import android.net.Uri
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.text.format.Formatter
import android.util.Log
import android.view.View
import android.view.ViewGroup
import android.webkit.ConsoleMessage
import android.webkit.ValueCallback
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.webkit.JavaScriptReplyProxy
import androidx.webkit.WebMessageCompat
import androidx.webkit.WebViewCompat
import androidx.webkit.WebViewFeature
import org.json.JSONObject
import java.io.ByteArrayInputStream
import java.io.File
import java.io.IOException
import java.util.Locale
import java.util.concurrent.Executors

/**
 * Hosts the upstream lean4game client in a WebView on the app-local origin
 * https://appassets.androidplatform.net. Static files come from the APK assets,
 * requests to `/api/` are answered by [ApiRouter] backed by the on-device Lean engine.
 */
class MainActivity : Activity() {
    private lateinit var content: ContentStore
    private var lean: LeanServer? = null
    private var router: ApiRouter? = null
    private var webView: WebView? = null
    private val main = Handler(Looper.getMainLooper())
    private val io = Executors.newCachedThreadPool()

    private var fileChooserCallback: ValueCallback<Array<Uri>>? = null
    private var pendingDownload: String? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setupSystemBars()
        content = ContentStore.get(this)
        setContentView(View(this).apply { setBackgroundColor(Color.WHITE) })
        // recovery and the first-launch install first, then the client
        prepareContent(content) { startApp() }
    }

    /** Runs [block] on the main thread unless this activity is gone meanwhile. */
    private fun onMain(block: () -> Unit) = main.post { if (!isDestroyed) block() }

    private var installErrorDialog: AlertDialog? = null

    /** A game's libraries could not be installed: say why, offer to try again. */
    private fun showInstallError(game: GameEntry, e: Throwable) {
        if (isFinishing || isDestroyed || installErrorDialog?.isShowing == true) return
        val message = if (e is NotEnoughStorage) getString(
            R.string.error_storage,
            Formatter.formatShortFileSize(this, e.needed),
            Formatter.formatShortFileSize(this, e.available),
        ) else getString(R.string.error_prepare, e.message ?: e.javaClass.simpleName)
        installErrorDialog = AlertDialog.Builder(this)
            .setTitle(getString(R.string.game_prepare_failed, game.title))
            .setMessage(message)
            // reloading restarts the game's Lean instance, which installs again
            .setPositiveButton(R.string.retry) { _, _ -> webView?.reload() }
            .setNegativeButton(R.string.close, null)
            .show()
    }

    /** The app's resources in LANGUAGE (a language tag of the client, e.g. `pt-BR`) */
    private fun localized(language: String): android.content.Context {
        val config = android.content.res.Configuration(resources.configuration)
        config.setLocale(java.util.Locale.forLanguageTag(language.ifEmpty { "en" }))
        return createConfigurationContext(config)
    }

    // ---- the game client ----

    @SuppressLint("SetJavaScriptEnabled")
    private fun startApp() {
        val server = LeanServer(
            launcher = LeanLauncher.forApp(this),
            ensureGame = { g -> content.ensureGame(g) },
            onInstallError = { g, e -> onMain { showInstallError(g, e) } },
            stoppedMessage = { lang -> localized(lang).getString(R.string.check_stopped) },
            stoppedRepeatedlyMessage = { getString(R.string.lean_stopped_repeatedly) },
            memoryOk = { memoryForSecondWorker() },
            hook = { name -> content.testHook(name) },
        )
        lean = server
        val games = content.games
        router = ApiRouter({ games }, server, prefetch = { g -> content.ensureGame(g) }, asset = { name ->
            try { assets.open(name).use { it.readBytes() } } catch (_: IOException) { null }
        })

        if (0 != (applicationInfo.flags and android.content.pm.ApplicationInfo.FLAG_DEBUGGABLE) || BuildConfig.WEBVIEW_DEBUG) {
            WebView.setWebContentsDebuggingEnabled(true)
        }
        val wv = WebView(this)
        webView = wv
        wv.settings.apply {
            javaScriptEnabled = true
            domStorageEnabled = true
            allowFileAccess = false
            allowContentAccess = true // the file chooser hands the page content:// URIs
            mediaPlaybackRequiresUserGesture = true
            setSupportMultipleWindows(false)
            textZoom = 100
        }
        if (!WebViewFeature.isFeatureSupported(WebViewFeature.WEB_MESSAGE_LISTENER)) {
            Log.e(TAG, "WebView too old: WEB_MESSAGE_LISTENER unsupported")
        }
        WebViewCompat.addWebMessageListener(wv, "LeanBridge", setOf(ORIGIN)) { _, message, sourceOrigin, isMainFrame, reply ->
            if (sourceOrigin.toString() != ORIGIN || !isMainFrame) return@addWebMessageListener
            onBridgeMessage(message, reply)
        }
        wv.webViewClient = object : WebViewClient() {
            override fun shouldInterceptRequest(view: WebView, request: WebResourceRequest): WebResourceResponse? =
                intercept(request)

            override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                val url = request.url
                // the client's menu entry of the Lean console (client/console-link.patch)
                if (url.host == HOST && url.path == "/console") {
                    startActivity(Intent(this@MainActivity, ConsoleActivity::class.java))
                    return true
                }
                if (url.host == HOST) return false
                // the Mathlib documentation the games link to is in the app
                DocsPaths.localUrl(url.toString())?.let { local ->
                    startActivity(Intent(this@MainActivity, DocsActivity::class.java).putExtra(DocsActivity.EXTRA_URL, local))
                    return true
                }
                // links leaving the app (e.g. to a game's repository) open elsewhere
                try {
                    startActivity(Intent(Intent.ACTION_VIEW, url))
                } catch (_: ActivityNotFoundException) {}
                return true
            }

            // the page to open next time (the client changes pages with the history API)
            override fun doUpdateVisitedHistory(view: WebView, url: String?, isReload: Boolean) {
                val u = Uri.parse(url ?: return)
                if (u.scheme != "https" || u.host != HOST) return
                val route = ResumePath.toSave(u.encodedPath) ?: return
                getSharedPreferences(PREFS, MODE_PRIVATE).edit().putString(KEY_PAGE, route).apply()
            }
        }
        wv.webChromeClient = object : WebChromeClient() {
            override fun onShowFileChooser(
                webView: WebView,
                filePathCallback: ValueCallback<Array<Uri>>,
                fileChooserParams: FileChooserParams,
            ): Boolean {
                fileChooserCallback?.onReceiveValue(null)
                fileChooserCallback = filePathCallback
                val intent = Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
                    addCategory(Intent.CATEGORY_OPENABLE)
                    type = "*/*"
                    putExtra(Intent.EXTRA_MIME_TYPES, arrayOf("application/json", "text/plain", "application/octet-stream"))
                }
                return try {
                    startActivityForResult(intent, REQUEST_OPEN)
                    true
                } catch (_: ActivityNotFoundException) {
                    fileChooserCallback = null
                    false
                }
            }

            override fun onConsoleMessage(m: ConsoleMessage): Boolean {
                Log.i("LeanWeb", "${m.messageLevel()}: ${m.message()} (${m.sourceId()}:${m.lineNumber()})")
                return true
            }
        }
        wv.layoutParams = ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT)
        setContentView(edgeToEdge(wv))
        // where the player was when Android last ended the app
        val start = ResumePath.resolve(getSharedPreferences(PREFS, MODE_PRIVATE).getString(KEY_PAGE, null)) { owner, repo ->
            games.firstOrNull { it.owner.equals(owner, true) && it.repo.equals(repo, true) }?.dir
        }
        Log.i(TAG, "opening $start")
        wv.loadUrl("$ORIGIN$start")
    }

    private fun onBridgeMessage(message: WebMessageCompat, reply: JavaScriptReplyProxy) {
        val msg = try { JSONObject(message.data ?: return) } catch (_: Exception) { return }
        when (msg.optString("type")) {
            "fetch" -> {
                val id = msg.getInt("id")
                val method = msg.getString("method")
                val path = msg.getString("path")
                val body = msg.optString("body", "")
                io.execute {
                    val r = router!!.handle(method, path, body)
                    val out = JSONObject()
                        .put("id", id)
                        .put("status", r.status)
                        .put("contentType", r.contentType)
                        .put("body", r.body?.toString(Charsets.UTF_8) ?: "")
                    onMain { reply.postMessage(out.toString()) }
                }
            }
            "copy" -> {
                val text = msg.optString("text")
                getSystemService(android.content.ClipboardManager::class.java)
                    ?.setPrimaryClip(android.content.ClipData.newPlainText("Lean", text))
                Log.i(TAG, "copied ${text.length} characters")
                // Android 13 and later confirm copies themselves
                if (android.os.Build.VERSION.SDK_INT < 33) {
                    android.widget.Toast.makeText(this, R.string.copied, android.widget.Toast.LENGTH_SHORT).show()
                }
            }
            "download" -> {
                pendingDownload = msg.optString("data")
                val intent = Intent(Intent.ACTION_CREATE_DOCUMENT).apply {
                    addCategory(Intent.CATEGORY_OPENABLE)
                    type = msg.optString("mime", "application/json")
                    putExtra(Intent.EXTRA_TITLE, msg.optString("name", "progress.json"))
                }
                try {
                    startActivityForResult(intent, REQUEST_SAVE)
                } catch (_: ActivityNotFoundException) {
                    pendingDownload = null
                }
            }
        }
    }

    @Deprecated("startActivityForResult keeps the app free of extra dependencies")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        when (requestCode) {
            REQUEST_OPEN -> {
                val uri = data?.data
                fileChooserCallback?.onReceiveValue(if (resultCode == RESULT_OK && uri != null) arrayOf(uri) else null)
                fileChooserCallback = null
            }
            REQUEST_SAVE -> {
                val text = pendingDownload
                pendingDownload = null
                val uri = data?.data
                if (resultCode == RESULT_OK && uri != null && text != null) {
                    io.execute {
                        try {
                            contentResolver.openOutputStream(uri, "wt")?.use { it.write(text.toByteArray(Charsets.UTF_8)) }
                        } catch (e: IOException) {
                            Log.e(TAG, "saving failed", e)
                        }
                    }
                }
            }
        }
    }

    private fun intercept(request: WebResourceRequest): WebResourceResponse? {
        val url = request.url
        if (url.host != HOST || url.scheme != "https") {
            // nothing may leave the device
            Log.w(TAG, "blocked request to $url")
            return WebResourceResponse("text/plain", "utf-8", 403, "Forbidden", emptyMap(), ByteArrayInputStream(ByteArray(0)))
        }
        val path = url.encodedPath ?: "/"
        if (path.startsWith("/api/")) {
            if (request.method != "GET") return null // handled by the bridge
            val r = router!!.handle("GET", path + (url.encodedQuery?.let { "?$it" } ?: ""), null)
            return response(r.status, r.contentType, r.body ?: ByteArray(0))
        }
        if (path == "/__app/bridge.js") return asset("web/bridge.js", "text/javascript")
        // the client's JuliaMono is the documentation's copy (scripts/apk-inputs.sh)
        if (path == "/__app/JuliaMono-Regular.ttf") return asset("docs/fonts/JuliaMono-Regular.ttf", "font/ttf")
        return staticFile(Uri.decode(path))
    }

    private fun staticFile(path: String): WebResourceResponse {
        val rel = path.trimStart('/')
        if (rel.isNotEmpty() && !rel.contains("..")) {
            val name = rel.substringAfterLast('/')
            if (name.contains('.')) {
                return asset("client/$rel", ApiRouter.mimeType(name))
            }
        }
        // client-side routes (e.g. /g/owner/game/world/1) all render index.html
        return serveIndex()
    }

    private fun serveIndex(): WebResourceResponse {
        val html = assets.open("client/index.html").use { it.readBytes().decodeToString() }
        val lang = JSONObject.quote(defaultLanguage())
        val inject = "<script>try{if(!localStorage.getItem('i18nextLng'))localStorage.setItem('i18nextLng',$lang)}catch(e){}</script>" +
            "<script src=\"/__app/bridge.js\"></script>"
        val out = html.replaceFirst("<head>", "<head>$inject")
        return response(200, "text/html", out.toByteArray(Charsets.UTF_8))
    }

    /** The device language if the client has a translation for it. */
    private fun defaultLanguage(): String {
        val l = Locale.getDefault()
        if (l.language == "pt") return "pt-BR"
        return if (l.language in CLIENT_LANGUAGES) l.language else "en"
    }

    private fun asset(name: String, mime: String): WebResourceResponse = try {
        response(200, mime, null, assets.open(name))
    } catch (_: IOException) {
        response(404, "text/plain", "Not found".toByteArray())
    }

    private fun response(status: Int, mime: String, body: ByteArray?, stream: java.io.InputStream? = null): WebResourceResponse {
        val reason = when (status) {
            200 -> "OK"; 201 -> "Created"; 204 -> "No Content"; 404 -> "Not Found"; 409 -> "Conflict"
            500 -> "Internal Server Error"; 504 -> "Gateway Timeout"; else -> "Status"
        }
        val textual = mime.startsWith("text/") || mime.contains("json") || mime.contains("javascript")
        return WebResourceResponse(
            mime, if (textual) "utf-8" else null, status, reason,
            mapOf("Cache-Control" to "no-cache"),
            stream ?: ByteArrayInputStream(body ?: ByteArray(0)),
        )
    }

    @Deprecated("Deprecated in Java")
    override fun onBackPressed() {
        val wv = webView
        if (wv != null && wv.canGoBack()) wv.goBack() else super.onBackPressed()
    }

    /**
     * Whether a second Lean worker fits: one with Mathlib takes about 250 MB of its own memory
     * (its library files are shared). See LeanServer.maxDocs.
     */
    private fun memoryForSecondWorker(): Boolean {
        val am = getSystemService(android.app.ActivityManager::class.java) ?: return false
        val info = android.app.ActivityManager.MemoryInfo()
        am.getMemoryInfo(info)
        return !info.lowMemory && info.availMem >= 1_000_000_000L
    }

    /** Low memory: Lean keeps fewer documents open (not when the app is merely hidden) */
    @Suppress("DEPRECATION") // the RUNNING_ levels, still sent before Android 14
    override fun onTrimMemory(level: Int) {
        super.onTrimMemory(level)
        if (level >= TRIM_MEMORY_BACKGROUND || level == TRIM_MEMORY_RUNNING_CRITICAL) {
            ConsoleEngine.peek()?.let { c -> io.execute { c.trim() } }
        }
        val server = lean ?: return
        // closing documents writes to Lean: not on the main thread
        when {
            level >= TRIM_MEMORY_BACKGROUND || level == TRIM_MEMORY_RUNNING_CRITICAL -> io.execute { server.trim(all = true) }
            level == TRIM_MEMORY_RUNNING_LOW -> io.execute { server.trim(all = false) }
        }
    }

    override fun onDestroy() {
        lean?.stopAll()
        webView?.destroy()
        super.onDestroy()
    }

    companion object {
        private const val TAG = "LeanOffline"
        const val HOST = "appassets.androidplatform.net"
        const val ORIGIN = "https://$HOST"
        private const val PREFS = "app"
        /** the client's last page, see [ResumePath] */
        private const val KEY_PAGE = "page"
        private const val REQUEST_OPEN = 1
        private const val REQUEST_SAVE = 2
        private val CLIENT_LANGUAGES = setOf("en", "de", "es", "fr", "it", "ko", "ru", "uk", "zh")
    }
}
