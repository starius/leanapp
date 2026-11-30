package app.leanoffline

import android.annotation.SuppressLint
import android.app.Activity
import android.app.AlertDialog
import android.content.ActivityNotFoundException
import android.content.Intent
import android.graphics.Color
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.text.format.Formatter
import android.util.Log
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.view.WindowInsets
import android.view.WindowInsetsController
import android.webkit.ConsoleMessage
import android.webkit.ValueCallback
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ProgressBar
import android.widget.TextView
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
        prepareContent()
    }

    /** Runs [block] on the main thread unless this activity is gone meanwhile. */
    private fun onMain(block: () -> Unit) = main.post { if (!isDestroyed) block() }

    // ---- preparation: recovery, then first-launch install ----

    /**
     * Waits for [ContentStore.prepare], which every activity of the process shares: a
     * recreated activity attaches to the running work instead of starting its own. The
     * progress screen appears only when there is something to install.
     */
    private fun prepareContent() {
        val pad = (24 * resources.displayMetrics.density).toInt()
        val title = TextView(this).apply { textSize = 20f; text = getString(R.string.preparing_title) }
        val detail = TextView(this).apply { textSize = 14f; text = getString(R.string.preparing_detail); setPadding(0, pad / 2, 0, pad) }
        val bar = ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal).apply { max = 1000 }
        val status = TextView(this).apply { textSize = 13f; setPadding(0, pad / 3, 0, 0) }
        val retry = Button(this).apply { text = getString(R.string.retry); visibility = android.view.View.GONE }
        val layout = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(pad, pad, pad, pad)
            setBackgroundColor(Color.WHITE)
            addView(title); addView(detail); addView(bar); addView(status); addView(retry)
        }
        var shown = false
        content.progressListener = { done, total ->
            onMain {
                if (!shown) { setContentView(edgeToEdge(layout)); shown = true }
                bar.progress = if (total > 0) (done * 1000 / total).toInt() else 0
                status.text = getString(
                    R.string.progress_of,
                    Formatter.formatShortFileSize(this, done),
                    Formatter.formatShortFileSize(this, total),
                )
            }
        }

        fun run() {
            retry.visibility = android.view.View.GONE
            content.prepare().whenComplete { _, err ->
                val e = if (err is java.util.concurrent.CompletionException) err.cause ?: err else err
                onMain {
                    if (e == null) {
                        content.progressListener = null
                        startApp()
                        return@onMain
                    }
                    Log.e(TAG, "content install failed", e)
                    if (!shown) { setContentView(edgeToEdge(layout)); shown = true }
                    status.text = if (e is NotEnoughStorage) getString(
                        R.string.error_storage,
                        Formatter.formatShortFileSize(this, e.needed),
                        Formatter.formatShortFileSize(this, e.available),
                    ) else getString(R.string.error_prepare, e.message ?: e.javaClass.simpleName)
                    retry.visibility = android.view.View.VISIBLE
                }
            }
        }
        retry.setOnClickListener { run() }
        run()
    }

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
        val nativeDir = File(applicationInfo.nativeLibraryDir)
        val server = LeanServer(
            leanExe = File(nativeDir, "liblean.so"),
            nativeLibDir = nativeDir,
            homeDir = filesDir,
            tmpDir = File(cacheDir, "tmp"),
            logDir = File(filesDir, "logs"),
            tzFile = installAsset("tz/UTC", File(filesDir, "tz/UTC")),
            ensureGame = { g -> content.ensureGame(g) },
            onInstallError = { g, e -> onMain { showInstallError(g, e) } },
            stoppedMessage = { lang -> localized(lang).getString(R.string.check_stopped) },
            stoppedRepeatedlyMessage = { getString(R.string.lean_stopped_repeatedly) },
            memoryOk = { memoryForSecondWorker() },
            hook = { name -> content.testHook(name) },
        )
        lean = server
        val games = content.games
        router = ApiRouter({ games }, server, prefetch = { g -> content.ensureGame(g) })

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
                if (url.host == HOST) return false
                // links leaving the app (e.g. to a game's repository) open elsewhere
                try {
                    startActivity(Intent(Intent.ACTION_VIEW, url))
                } catch (_: ActivityNotFoundException) {}
                return true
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
        wv.loadUrl("$ORIGIN/")
    }

    // ---- system bars ----

    /**
     * Apps targeting Android 15+ are always drawn edge to edge, behind the status and
     * navigation bars. Draw edge to edge on every version and keep the content clear of
     * the bars, display cutouts and the keyboard ourselves.
     */
    @Suppress("DEPRECATION")
    private fun setupSystemBars() {
        window.decorView // creates the decor; the insets controller needs it
        window.statusBarColor = Color.TRANSPARENT
        window.navigationBarColor = Color.TRANSPARENT
        if (Build.VERSION.SDK_INT >= 30) {
            window.setDecorFitsSystemWindows(false)
            // white status bar icons on the blue strip, dark navigation icons on white
            window.insetsController?.setSystemBarsAppearance(
                WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS,
                WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS or WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS,
            )
        } else {
            window.decorView.systemUiVisibility = View.SYSTEM_UI_FLAG_LAYOUT_STABLE or
                View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN or View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION or
                View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR
        }
    }

    /** [content] between a strip under the status bar and one under the navigation bar or keyboard. */
    @Suppress("DEPRECATION")
    private fun edgeToEdge(content: View): View {
        val top = View(this).apply { setBackgroundColor(BAR_COLOR) }
        val bottom = View(this).apply { setBackgroundColor(Color.WHITE) }
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(Color.WHITE)
            addView(top, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0))
            addView(content, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f))
            addView(bottom, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0))
        }
        root.setOnApplyWindowInsetsListener { v, insets ->
            val l: Int; val t: Int; val r: Int; val b: Int
            if (Build.VERSION.SDK_INT >= 30) {
                val i = insets.getInsets(
                    WindowInsets.Type.systemBars() or WindowInsets.Type.displayCutout() or WindowInsets.Type.ime(),
                )
                l = i.left; t = i.top; r = i.right; b = i.bottom
            } else {
                l = insets.systemWindowInsetLeft; t = insets.systemWindowInsetTop
                r = insets.systemWindowInsetRight; b = insets.systemWindowInsetBottom
            }
            v.setPadding(l, 0, r, 0)
            if (top.layoutParams.height != t || bottom.layoutParams.height != b) {
                top.layoutParams = top.layoutParams.apply { height = t }
                bottom.layoutParams = bottom.layoutParams.apply { height = b }
            }
            if (Build.VERSION.SDK_INT >= 30) WindowInsets.CONSUMED else insets.consumeSystemWindowInsets()
        }
        return root
    }

    private fun installAsset(name: String, dest: File): File? = try {
        if (!dest.exists()) {
            dest.parentFile?.mkdirs()
            assets.open(name).use { input -> dest.outputStream().use { input.copyTo(it) } }
        }
        dest
    } catch (e: IOException) {
        Log.w(TAG, "could not install $name", e)
        null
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
        /** the lean4game client's `--color-primary`, behind the status bar */
        private val BAR_COLOR = Color.rgb(0x10, 0x70, 0xb0)
        private const val REQUEST_OPEN = 1
        private const val REQUEST_SAVE = 2
        private val CLIENT_LANGUAGES = setOf("en", "de", "es", "fr", "it", "ko", "ru", "uk", "zh")
    }
}
