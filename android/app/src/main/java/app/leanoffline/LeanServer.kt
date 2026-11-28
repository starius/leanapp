package app.leanoffline

import android.util.Log
import org.json.JSONArray
import org.json.JSONObject
import java.io.BufferedInputStream
import java.io.File
import java.io.FileWriter
import java.io.IOException
import java.io.InputStream
import java.io.OutputStream
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.TimeZone
import java.util.UUID
import java.util.concurrent.CompletableFuture
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.ExecutionException
import java.util.concurrent.Executors
import java.util.concurrent.ScheduledFuture
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicBoolean
import java.util.concurrent.atomic.AtomicLong
import java.util.concurrent.atomic.AtomicReference

/*
 * The Lean side of lean4game's server (`server/src/lean/`, v4.36.0), running the
 * engine as a child process instead of `lake serve`:
 *  - one `lean --server` per instance, LSP over stdio, started once the game's libraries
 *    are installed (ContentStore.ensureGame); until then the instance is `loading`,
 *  - a check writes a virtual document `import GameServer` + level source + `Runner …`
 *    and calls the `Game.checkProof` RPC,
 *  - one running check per instance; a newer check replaces a queued one (409),
 *    a check is abandoned after CHECK_TIMEOUT_MS (504), at most MAX_OPEN_DOCS documents.
 */

open class ApiError(val status: Int, message: String) : Exception(message)

/** Minimal LSP/JSON-RPC client over a process's stdio. */
class LspConnection(
    private val input: InputStream,
    private val output: OutputStream,
    private val onNotification: (String, JSONObject?) -> Unit,
) {
    private val nextId = AtomicLong(1)
    private val pending = ConcurrentHashMap<Long, CompletableFuture<Any?>>()
    @Volatile private var closed = false

    init {
        Thread({ readLoop() }, "lean-lsp-reader").apply { isDaemon = true }.start()
    }

    fun request(method: String, params: Any?): CompletableFuture<Any?> {
        val id = nextId.getAndIncrement()
        val f = CompletableFuture<Any?>()
        if (closed) {
            f.completeExceptionally(IOException("Lean server exited"))
            return f
        }
        pending[id] = f
        try {
            send(JSONObject().put("jsonrpc", "2.0").put("id", id).put("method", method).put("params", params ?: JSONObject.NULL))
        } catch (e: IOException) {
            pending.remove(id)
            f.completeExceptionally(e)
        }
        return f
    }

    fun notify(method: String, params: Any?) {
        send(JSONObject().put("jsonrpc", "2.0").put("method", method).put("params", params ?: JSONObject.NULL))
    }

    @Synchronized
    private fun send(msg: JSONObject) {
        val body = msg.toString().toByteArray(Charsets.UTF_8)
        output.write("Content-Length: ${body.size}\r\n\r\n".toByteArray(Charsets.US_ASCII))
        output.write(body)
        output.flush()
    }

    private fun readLoop() {
        val inp = BufferedInputStream(input, 1 shl 16)
        try {
            while (true) {
                var length = -1
                while (true) {
                    val line = readLine(inp) ?: return
                    if (line.isEmpty()) break
                    val colon = line.indexOf(':')
                    if (colon > 0 && line.substring(0, colon).trim().equals("Content-Length", true)) {
                        length = line.substring(colon + 1).trim().toInt()
                    }
                }
                if (length < 0) continue
                val body = ByteArray(length)
                var off = 0
                while (off < length) {
                    val n = inp.read(body, off, length - off)
                    if (n < 0) return
                    off += n
                }
                dispatch(JSONObject(String(body, Charsets.UTF_8)))
            }
        } catch (e: Exception) {
            Log.w(TAG, "LSP reader stopped", e)
        } finally {
            closed = true
            val err = IOException("Lean server exited")
            pending.values.forEach { it.completeExceptionally(err) }
            pending.clear()
        }
    }

    private fun dispatch(msg: JSONObject) {
        val hasId = msg.has("id") && !msg.isNull("id")
        val method = msg.optString("method", "")
        when {
            hasId && method.isNotEmpty() -> // a request from the server: answer it neutrally
                try {
                    send(JSONObject().put("jsonrpc", "2.0").put("id", msg.get("id")).put("result", JSONObject.NULL))
                } catch (_: IOException) {}
            hasId -> {
                val f = pending.remove(msg.getLong("id")) ?: return
                if (msg.has("error")) {
                    val e = msg.getJSONObject("error")
                    f.completeExceptionally(LspError(e.optInt("code"), e.optString("message")))
                } else f.complete(if (msg.isNull("result")) null else msg.get("result"))
            }
            method.isNotEmpty() -> onNotification(method, msg.optJSONObject("params"))
        }
    }

    private fun readLine(inp: InputStream): String? {
        val sb = StringBuilder()
        while (true) {
            val c = inp.read()
            if (c < 0) return null
            if (c == '\n'.code) return sb.toString().trimEnd('\r')
            sb.append(c.toChar())
        }
    }

    class LspError(val code: Int, message: String) : Exception(message)

    companion object { private const val TAG = "LeanLsp" }
}

class CheckSupersededException : ApiError(409, "Superseded by a newer check")
/** Installing the game's libraries failed; 507 when storage ran out. */
class InstallException(status: Int, message: String) : ApiError(status, message)
class CheckTimeoutException : ApiError(504, "Proof check timed out")

internal class OpenDoc(val uri: String, var version: Int, var text: String)

internal class QueuedCheck(
    val task: () -> JSONObject,
    val onTimeout: () -> Unit,
    val result: CompletableFuture<JSONObject>,
)

class LeanInstance(
    val id: String,
    val game: GameEntry,
    val startedAt: Date,
) {
    @Volatile var status = "starting"
    @Volatile var exitCode: Int? = null
    /** the game's libraries are being installed; no process yet */
    @Volatile var installing = true
    /** why the instance ended before its process started, e.g. not enough storage */
    @Volatile var error: ApiError? = null
    /** set once, under the server's lifecycle lock */
    @Volatile var process: Process? = null
    @Volatile var lsp: LspConnection? = null
    @Volatile var ready = false
    /** completes when the libraries are installed and the LSP is initialized; fails on stop */
    val lspReady = CompletableFuture<Unit>()
    /** first lines Lean is still processing, by document URI (`$/lean/fileProgress`) */
    val processing = ConcurrentHashMap<String, List<Int>>()
    @Volatile var lastActivityAt = System.currentTimeMillis()

    // check queue (openDocuments.ts)
    val slotLock = Any()
    var running = false
    internal var queued: QueuedCheck? = null
    internal val openDocs = LinkedHashMap<String, OpenDoc>()

    fun phase(): String {
        if (status == "exited") return "idle"
        if (installing) return "loading"
        if (!ready) return "starting"
        val lines = processing.values.flatten()
        if (lines.contains(0)) return "loading"
        if (lines.isNotEmpty() || synchronized(slotLock) { running }) return "checking"
        return "idle"
    }

    fun toJson(): JSONObject = JSONObject()
        .put("id", id)
        .put("status", status)
        .put("startedAt", iso(startedAt))
        .put("exitCode", exitCode ?: JSONObject.NULL)
        .put("phase", phase())
        .apply { error?.let { put("error", it.message) } }

    companion object {
        fun iso(d: Date): String = SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss.SSS'Z'", Locale.US)
            .apply { timeZone = TimeZone.getTimeZone("UTC") }.format(d)
    }
}

class LeanServer(
    private val leanExe: File,
    private val nativeLibDir: File,
    private val homeDir: File,
    private val tmpDir: File,
    private val logDir: File,
    /** a TZif file; Android has no /etc/localtime, which Lean reads otherwise */
    private val tzFile: File?,
    /** installs the game's libraries if needed, see ContentStore.ensureGame */
    private val ensureGame: (GameEntry) -> CompletableFuture<Unit>,
    /** tells the user that a game could not be prepared */
    private val onInstallError: (GameEntry, Throwable) -> Unit,
    /** the error for a command Lean stopped at without one, in a language (see CheckResults) */
    private val stoppedMessage: (language: String) -> String,
    /** test builds: errors containing this are made lost, see CheckResults.loseError */
    private val loseError: String? = null,
) {
    private val instances = ConcurrentHashMap<String, LeanInstance>()
    private val scheduler = Executors.newScheduledThreadPool(2)
    private val workers = Executors.newCachedThreadPool()

    init {
        scheduler.scheduleWithFixedDelay({ cleanup() }, 30, 30, TimeUnit.SECONDS)
    }

    /** guards which instance is current and the start/stop of processes */
    private val lifecycle = Any()
    private var current: LeanInstance? = null

    /**
     * Creates the instance at once (`loading`), stopping any other: one active engine at a
     * time keeps memory use acceptable on phones. The process starts once the game's
     * libraries are installed, unless the instance was stopped or replaced meanwhile.
     */
    fun start(game: GameEntry): LeanInstance {
        val instance = LeanInstance(UUID.randomUUID().toString(), game, Date())
        synchronized(lifecycle) {
            instances.values.filter { it.status != "exited" }.forEach { stopLocked(it) }
            instances[instance.id] = instance
            current = instance
        }
        ensureGame(game).whenComplete { _, e ->
            if (e != null) fail(instance, unwrap(e)) else workers.execute { launch(instance) }
        }
        return instance
    }

    private fun fail(instance: LeanInstance, e: Throwable) {
        val err = when (e) {
            is NotEnoughStorage -> InstallException(507, "Could not prepare ${instance.game.title}. ${e.message}")
            else -> InstallException(500, "Could not prepare ${instance.game.title}: ${e.message}")
        }
        synchronized(lifecycle) {
            instance.installing = false
            if (instance.status == "exited") return // stopped meanwhile: nobody waits for it
            instance.error = err
            instance.status = "exited"
            if (current === instance) current = null
        }
        instance.lspReady.completeExceptionally(err)
        onInstallError(instance.game, e)
    }

    /** Starts the process of [instance] if it is still the current one. */
    private fun launch(instance: LeanInstance) {
        val lsp: LspConnection
        synchronized(lifecycle) {
            instance.installing = false
            if (current !== instance || instance.status == "exited") return
            val process = try {
                spawn(instance.game)
            } catch (e: IOException) {
                instance.status = "exited"
                current = null
                instance.lspReady.completeExceptionally(e)
                Log.e(TAG, "could not start Lean", e)
                return
            }
            lsp = LspConnection(process.inputStream, process.outputStream) { method, params ->
                if (method == "\$/lean/fileProgress" && params != null) {
                    val uri = params.getJSONObject("textDocument").getString("uri")
                    val ps = params.optJSONArray("processing") ?: JSONArray()
                    val lines = (0 until ps.length()).map {
                        ps.getJSONObject(it).getJSONObject("range").getJSONObject("start").getInt("line")
                    }
                    if (lines.isEmpty()) instance.processing.remove(uri) else instance.processing[uri] = lines
                }
            }
            instance.process = process
            instance.lsp = lsp
            instance.status = "running"
            logStderr(instance, process)
            Thread({
                val code = process.waitFor()
                instance.status = "exited"
                if (instance.exitCode == null) instance.exitCode = code
                instance.lspReady.completeExceptionally(IOException("Lean server exited with code $code"))
                synchronized(instance.slotLock) {
                    instance.queued?.result?.completeExceptionally(IOException("Lean server exited"))
                    instance.queued = null
                    instance.openDocs.clear()
                }
                Log.i(TAG, "instance ${instance.id} exited with $code")
            }, "lean-wait-${instance.id}").apply { isDaemon = true }.start()
        }
        // the handshake runs outside the lock
        lsp.request(
            "initialize",
            JSONObject().put("processId", android.os.Process.myPid()).put("rootUri", JSONObject.NULL)
                .put("capabilities", JSONObject()),
        ).whenComplete { _, e ->
            if (e != null) instance.lspReady.completeExceptionally(unwrap(e))
            else {
                try {
                    lsp.notify("initialized", JSONObject())
                    instance.ready = true
                    instance.lspReady.complete(Unit)
                } catch (e2: Exception) {
                    instance.lspReady.completeExceptionally(e2)
                }
            }
        }
    }

    private fun spawn(game: GameEntry): Process {
        val args = mutableListOf(leanExe.path, "--server")
        val opts = game.options
        for (k in opts.keys()) args += "-D$k=${opts.get(k)}"
        val pb = ProcessBuilder(args).directory(game.dir)
        val env = pb.environment()
        env.remove("LEAN_SYSROOT")
        env.remove("LAKE")
        env["LEAN_PATH"] = game.leanPath.joinToString(":") { it.path }
        // module names of documents, as Lake would derive them
        env["LEAN_SRC_PATH"] = game.dir.path
        env["LEAN_WORKER_PATH"] = leanExe.path
        env["LD_LIBRARY_PATH"] = nativeLibDir.path
        env["HOME"] = homeDir.path
        env["TMPDIR"] = tmpDir.path
        if (tzFile != null) env["TZ"] = ":" + tzFile.path
        tmpDir.mkdirs()
        return pb.start()
    }

    fun get(id: String): LeanInstance? = instances[id]

    fun countActive(): Int = instances.values.count { it.status != "exited" }

    fun touch(id: String): Boolean {
        val i = instances[id] ?: return false
        if (i.status == "exited") return false
        i.lastActivityAt = System.currentTimeMillis()
        return true
    }

    fun stop(id: String): Boolean {
        val i = instances[id] ?: return false
        synchronized(lifecycle) { stopLocked(i) }
        return true
    }

    private fun stopLocked(i: LeanInstance) {
        if (i.status == "exited") return
        i.status = "exited"
        if (current === i) current = null
        i.process?.let { p ->
            p.destroy()
            scheduler.schedule({ if (p.isAlive) p.destroyForcibly() }, 3, TimeUnit.SECONDS)
        }
        // releases checks still waiting for the installation or the LSP
        i.lspReady.completeExceptionally(IOException("Lean server stopped"))
    }

    fun stopAll() = instances.keys.forEach { stop(it) }

    private fun cleanup() {
        val now = System.currentTimeMillis()
        for (i in instances.values) {
            val running = synchronized(i.slotLock) { i.running }
            if (i.status != "exited" && !running && now - i.lastActivityAt > IDLE_MS) {
                Log.i(TAG, "stopping idle instance ${i.id}")
                stop(i.id)
            }
            if (i.status == "exited" && now - i.lastActivityAt > 60 * 60_000L) instances.remove(i.id)
        }
    }

    private fun logStderr(instance: LeanInstance, process: Process) {
        logDir.mkdirs()
        logDir.listFiles()?.sortedBy { it.lastModified() }?.dropLast(5)?.forEach { it.delete() }
        val log = File(logDir, "lean-${instance.id}.log")
        Thread({
            try {
                FileWriter(log).use { w ->
                    process.errorStream.bufferedReader().forEachLine { line ->
                        Log.w(TAG, "[lean] $line")
                        w.write(line); w.write("\n"); w.flush()
                    }
                }
            } catch (_: IOException) {}
        }, "lean-stderr").apply { isDaemon = true }.start()
    }

    // ---- proof checks (proofCheck.ts) ----

    fun check(instance: LeanInstance, input: JSONObject): JSONObject {
        val current = CheckDoc()
        val f = scheduleCheck(
            instance,
            task = { checkAux(instance, input, current) },
            onTimeout = {
                current.timedOut = true
                current.uri?.let { closeDoc(instance, it, current.doc) }
            },
        )
        val result = try {
            f.get()
        } catch (e: ExecutionException) {
            throw e.cause ?: e
        }
        val tactics = input.optJSONArray("tactics")?.let { a -> (0 until a.length()).map { a.optString(it) } }
        val checked = loseError?.let { CheckResults.loseError(result, it) } ?: result
        return CheckResults.explainSilentStop(CheckResults.dropDuplicates(checked), tactics ?: emptyList(),
            stoppedMessage(input.optString("language", "en")))
    }

    private class CheckDoc {
        @Volatile var uri: String? = null
        @Volatile var doc: OpenDoc? = null
        @Volatile var timedOut = false
    }

    private fun checkAux(instance: LeanInstance, input: JSONObject, current: CheckDoc): JSONObject {
        val lsp = lspOf(instance)
        val world = input.getString("world")
        val level = input.getInt("level")
        val difficulty = input.optInt("difficulty", 2)
        val inventory = input.optJSONArray("inventory") ?: JSONArray()
        val tactics = input.optJSONArray("tactics") ?: JSONArray()
        val hovers = input.optBoolean("hovers", false)

        val gameData = File(instance.game.dir, ".lake/gamedata")
        val levelFile = safeChild(gameData, "level__${world}__$level.json")
        if (levelFile == null || !levelFile.exists()) throw IOException("Could not find world '$world', level '$level'.")
        val gameFile = File(gameData, "game.json")
        if (!gameFile.exists()) throw IOException("Could not find the requested game.")
        val levelData = JSONObject(levelFile.readText())
        val gameName = JSONObject(gameFile.readText()).getString("name")

        val modulePath = levelData.getString("module").split('.').joinToString("/") + ".lean"
        val sourceFile = File(instance.game.dir, modulePath)
        val originalContent = sourceFile.readText()

        val steps = (0 until tactics.length())
            .map { tactics.getString(it).trimEnd().split("\n") }
            .filter { lines -> lines.any { it.trim().isNotEmpty() } }
        val tacticBlock = steps.flatten().joinToString("\n") { "  $it" }
        val inventoryFormatted = "[" + (0 until inventory.length()).joinToString(", ") { jsonString(inventory.getString(it)) } + "]"
        val header = "import GameServer\n" +
            "$originalContent\n\n" +
            "Runner \"$gameName\" \"$world\" $level " +
            "(difficulty := $difficulty) " +
            "(inventory := $inventoryFormatted) " +
            ":= by\n"
        val content = "$header$tacticBlock\n"
        val proofStartLine = header.split("\n").size - 1
        val uri = "file://" + sourceFile.absolutePath

        if (current.timedOut) throw CheckTimeoutException()
        current.uri = uri
        try {
            val doc = syncDoc(instance, uri, content)
            current.doc = doc
            await(lsp.request("textDocument/waitForDiagnostics", JSONObject().put("uri", uri).put("version", doc.version)))
            val position = JSONObject().put("line", proofStartLine).put("character", 0)
            val session = await(lsp.request("\$/lean/rpc/connect", JSONObject().put("uri", uri))) as JSONObject
            val params = JSONObject()
                .put("gameId", gameName)
                .put("worldId", world)
                .put("levelId", level)
                .put("proofStartLine", proofStartLine)
                .put("stepLines", JSONArray(steps.map { it.size }))
                .put("hovers", hovers)
            val result = await(
                lsp.request(
                    "\$/lean/rpc/call",
                    JSONObject()
                        .put("textDocument", JSONObject().put("uri", uri))
                        .put("position", position)
                        .put("sessionId", session.get("sessionId"))
                        .put("method", "Game.checkProof")
                        .put("params", params),
                ),
            )
            return result as? JSONObject ?: throw IOException("unexpected check result")
        } catch (e: Exception) {
            // start over with a fresh file worker on the next check
            closeDoc(instance, uri, current.doc)
            if (e.message?.contains("No RPC method 'Game.checkProof'") == true) {
                throw IOException("Could not load the imports of the level. Is the game fully built?", e)
            }
            throw e
        }
    }

    private fun scheduleCheck(instance: LeanInstance, task: () -> JSONObject, onTimeout: () -> Unit): CompletableFuture<JSONObject> {
        val check = QueuedCheck(task, onTimeout, CompletableFuture())
        synchronized(instance.slotLock) {
            if (!instance.running) {
                instance.running = true
                runCheck(instance, check)
            } else {
                instance.queued?.result?.completeExceptionally(CheckSupersededException())
                instance.queued = check
            }
        }
        return check.result
    }

    private fun runCheck(instance: LeanInstance, check: QueuedCheck) {
        val done = AtomicBoolean(false)
        val timer = AtomicReference<ScheduledFuture<*>?>(null)
        fun finish() {
            if (!done.compareAndSet(false, true)) return
            timer.get()?.cancel(false)
            synchronized(instance.slotLock) {
                val next = instance.queued
                instance.queued = null
                if (next != null) runCheck(instance, next) else instance.running = false
            }
        }
        workers.execute {
            // the timeout covers the check, not installing the libraries and starting Lean;
            // a stop or a failed installation ends this wait
            try {
                instance.lspReady.get()
            } catch (e: ExecutionException) {
                check.result.completeExceptionally(e.cause ?: e)
                finish()
                return@execute
            }
            timer.set(scheduler.schedule({
                if (!done.get()) {
                    try { check.onTimeout() } catch (_: Exception) {}
                    check.result.completeExceptionally(CheckTimeoutException())
                    finish()
                }
            }, CHECK_TIMEOUT_MS, TimeUnit.MILLISECONDS))
            try {
                check.result.complete(check.task())
            } catch (e: Throwable) {
                check.result.completeExceptionally(e)
            } finally {
                finish()
            }
        }
    }

    private fun lspOf(instance: LeanInstance): LspConnection =
        instance.lsp ?: throw IOException("Lean server is not running")

    private fun closeDoc(instance: LeanInstance, uri: String, expected: OpenDoc?) {
        synchronized(instance.openDocs) {
            val docs = instance.openDocs
            if (expected != null && docs[uri] !== expected) return
            if (docs.remove(uri) == null && expected == null) return
        }
        instance.processing.remove(uri)
        try {
            lspOf(instance).notify("textDocument/didClose", JSONObject().put("textDocument", JSONObject().put("uri", uri)))
        } catch (_: Exception) {}
    }

    private fun syncDoc(instance: LeanInstance, uri: String, text: String): OpenDoc {
        val toClose = mutableListOf<String>()
        val doc: OpenDoc
        synchronized(instance.openDocs) {
            val docs = instance.openDocs
            var d = docs[uri]
            if (d == null) {
                d = OpenDoc(uri, 1, text)
                lspOf(instance).notify(
                    "textDocument/didOpen",
                    JSONObject()
                        .put("textDocument", JSONObject().put("uri", uri).put("languageId", "lean4").put("version", d.version).put("text", text))
                        // never build anything: the game ships fully built
                        .put("dependencyBuildMode", "never"),
                )
            } else if (d.text != text) {
                d.version++
                d.text = text
                lspOf(instance).notify(
                    "textDocument/didChange",
                    JSONObject()
                        .put("textDocument", JSONObject().put("uri", uri).put("version", d.version))
                        .put("contentChanges", JSONArray().put(JSONObject().put("text", text))),
                )
            }
            docs.remove(uri)
            docs[uri] = d
            for (old in docs.keys.toList()) {
                if (docs.size - toClose.size <= MAX_OPEN_DOCS) break
                toClose += old
            }
            doc = d
        }
        toClose.forEach { closeDoc(instance, it, null) }
        return doc
    }

    private fun await(f: CompletableFuture<Any?>): Any? = try {
        f.get()
    } catch (e: ExecutionException) {
        throw e.cause ?: e
    }

    private fun unwrap(e: Throwable): Throwable = if (e is java.util.concurrent.CompletionException) e.cause ?: e else e

    companion object {
        private const val TAG = "LeanServer"
        const val CHECK_TIMEOUT_MS = 120_000L
        const val MAX_OPEN_DOCS = 1
        const val IDLE_MS = 10 * 60_000L

        fun safeChild(dir: File, name: String): File? {
            val f = File(dir, name)
            return if (f.canonicalPath.startsWith(dir.canonicalPath + File.separator)) f else null
        }

        /** `JSON.stringify` of a string (unlike `JSONObject.quote`, `/` stays unescaped). */
        fun jsonString(s: String): String {
            val sb = StringBuilder("\"")
            for (c in s) {
                when (c) {
                    '"' -> sb.append("\\\"")
                    '\\' -> sb.append("\\\\")
                    '\n' -> sb.append("\\n")
                    '\r' -> sb.append("\\r")
                    '\t' -> sb.append("\\t")
                    '\b' -> sb.append("\\b")
                    '\u000C' -> sb.append("\\f")
                    else -> if (c < ' ') sb.append(String.format("\\u%04x", c.code)) else sb.append(c)
                }
            }
            return sb.append('"').toString()
        }
    }
}
