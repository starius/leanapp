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
import java.util.concurrent.atomic.AtomicInteger
import java.util.concurrent.atomic.AtomicLong
import java.util.concurrent.atomic.AtomicReference

/*
 * The Lean side of lean4game's server (`server/src/lean/`, v4.36.0), running the
 * engine as a child process instead of `lake serve`:
 *  - one `lean --server` per instance, LSP over stdio, started once the game's libraries
 *    are installed (ContentStore.ensureGame); until then the instance is `loading`,
 *  - a check writes a virtual document `import GameServer` + level source + `Runner …`
 *    and calls the `Game.checkProof` RPC; levels with the same imports share a document
 *    (GameDocuments), and one more document may be opened ahead of time (`prepare`),
 *  - one running check per instance; a newer check replaces a queued one (409); a check
 *    that takes longer than CHECK_TIMEOUT_MS ends the instance (504),
 *  - an instance whose process ended answers like an unknown one (404): the client starts
 *    a new one.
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
    /** Lean's output ended */
    @Volatile var closed = false
        private set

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
/**
 * The instance's Lean process has ended (stopped when idle, replaced, timed out, or killed by the
 * system): like an unknown instance, so that the client starts a new one and checks again.
 */
class InstanceGoneException : ApiError(404, "Instance not found")
/** The Lean process could not be started (shown, not retried: a 404 would have the client retry it) */
class LaunchException(message: String) : ApiError(500, message)
/** Lean of this game died unexpectedly again and again; starting it waits for the player's retry. */
class StoppedRepeatedlyException(message: String) : ApiError(503, message)

/** An open document: [key] tells which levels it checks, see [GameDocuments] */
internal class OpenDoc(val key: String, val uri: String, var version: Int, var text: String) {
    /** opened ahead of time by [LeanServer.prepare] and not used by a check since */
    var speculative = false
}

/** The virtual document of a check: the level's source followed by the `Runner` of the proof */
internal class LevelDoc(
    val key: String,
    val uri: String,
    val text: String,
    val proofStartLine: Int,
    val gameName: String,
    /** the number of lines of each step of the proof */
    val stepLines: List<Int>,
)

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
    /** completes once the end of the process is recorded, also whether it was unexpected */
    val exitRecorded = CompletableFuture<Unit>()
    /** first lines Lean is still processing, by document URI (`$/lean/fileProgress`) */
    val processing = ConcurrentHashMap<String, List<Int>>()
    @Volatile var lastActivityAt = System.currentTimeMillis()

    // check queue (openDocuments.ts); `running` is also held by a preparation, see LeanServer.prepare
    val slotLock = Any()
    var running = false
    internal var queued: QueuedCheck? = null
    /** a level to load ahead of time once no check runs or waits, see LeanServer.prepare */
    internal var pendingPrepare: Pair<String, Int>? = null
    /** by key, the most recently used last */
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
    /** the error when Lean of a game was stopped again and again, see [StoppedRepeatedlyException] */
    private val stoppedRepeatedlyMessage: () -> String = { "Lean stopped unexpectedly several times." },
    /** whether the device has memory to spare for a second Lean worker, see [maxDocs] */
    private val memoryOk: () -> Boolean = { true },
    /**
     * Test builds: `loseError` (errors containing it are made lost, see CheckResults.loseError),
     * `checkTimeoutMs`, `slowCheck` (a check whose proof contains it waits on Lean for a version
     * of its document that never comes) and `maxDocs`.
     */
    private val hook: (String) -> String? = { null },
) {
    private val instances = ConcurrentHashMap<String, LeanInstance>()
    private val scheduler = Executors.newScheduledThreadPool(2)
    private val workers = Executors.newCachedThreadPool()
    private val documents = ConcurrentHashMap<String, GameDocuments>()
    private val checkTimeoutMs = hook("checkTimeoutMs")?.toLongOrNull() ?: CHECK_TIMEOUT_MS

    init {
        scheduler.scheduleWithFixedDelay({ cleanup() }, 30, 30, TimeUnit.SECONDS)
    }

    /** guards which instance is current, the start/stop of processes and the crash records */
    private val lifecycle = Any()
    private var current: LeanInstance? = null
    /** by game: when its Lean processes died unexpectedly, the last [DEATH_WINDOW_MS] */
    private val deaths = HashMap<String, MutableList<Long>>()
    /** games whose Lean is not started again until the player retries, see [unblock] */
    private val blocked = HashSet<String>()

    /**
     * Creates the instance at once (`loading`), stopping any other: one active engine at a
     * time keeps memory use acceptable on phones. The process starts once the game's
     * libraries are installed, unless the instance was stopped or replaced meanwhile.
     * After [MAX_DEATHS] unexpected deaths of the game's Lean within [DEATH_WINDOW_MS], starting
     * fails (503) until [unblock]: otherwise a system that keeps killing Lean, e.g. for lack of
     * memory, would have the client start it again and again.
     */
    fun start(game: GameEntry): LeanInstance {
        val instance = LeanInstance(UUID.randomUUID().toString(), game, Date())
        synchronized(lifecycle) {
            if (game.id in blocked) throw StoppedRepeatedlyException(stoppedRepeatedlyMessage())
            instances.values.filter { it.status != "exited" }.forEach { stopLocked(it) }
            instances[instance.id] = instance
            current = instance
        }
        ensureGame(game).whenComplete { _, e ->
            if (e != null) fail(instance, unwrap(e)) else workers.execute { launch(instance) }
        }
        return instance
    }

    /** The player asked to try again: Lean of [game] may be started again */
    fun unblock(game: GameEntry) {
        synchronized(lifecycle) {
            blocked.remove(game.id)
            deaths.remove(game.id)
        }
    }

    private fun recordDeathLocked(game: GameEntry) {
        val now = System.currentTimeMillis()
        val list = deaths.getOrPut(game.id) { mutableListOf() }
        list.add(now)
        list.removeAll { now - it > DEATH_WINDOW_MS }
        if (list.size >= MAX_DEATHS) {
            blocked.add(game.id)
            deaths.remove(game.id)
        }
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
                val err = LaunchException("Could not start Lean: ${e.message}")
                instance.error = err
                instance.status = "exited"
                current = null
                instance.lspReady.completeExceptionally(err)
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
                val unexpected: Boolean
                synchronized(lifecycle) {
                    // the app's own stops mark the instance before ending the process
                    unexpected = instance.status != "exited"
                    instance.status = "exited"
                    if (current === instance) current = null
                    if (unexpected) recordDeathLocked(instance.game)
                }
                instance.exitRecorded.complete(Unit)
                if (instance.exitCode == null) instance.exitCode = code
                instance.lspReady.completeExceptionally(IOException("Lean server exited with code $code"))
                // 404, or 503 if this death made the app stop starting the game's Lean
                val gone = ended(instance) ?: InstanceGoneException()
                synchronized(instance.slotLock) {
                    instance.queued?.result?.completeExceptionally(gone)
                    instance.queued = null
                }
                synchronized(instance.openDocs) { instance.openDocs.clear() }
                Log.i(TAG, "instance ${instance.id} exited with $code" + if (unexpected) " unexpectedly" else "")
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

    /**
     * The system is low on memory: closes the documents opened ahead of time, and with [all]
     * every document but the most recently used one (the one a running check uses).
     */
    fun trim(all: Boolean) {
        for (i in instances.values) {
            if (i.status == "exited") continue
            synchronized(i.openDocs) {
                val docs = i.openDocs.values.toList()
                // the document of a running check is the most recent one a check used
                val keep = docs.lastOrNull { !it.speculative }
                docs.filter { it.speculative || (all && it !== keep) }.forEach { closeLocked(i, it) }
            }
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

    /**
     * Why [instance] cannot check anymore: its installation's error, or that its process ended
     * (404: the client starts a new instance). While the game's Lean is not started again after
     * repeated deaths (see [start]), 503 with the explanation: a 404 would have the client try to
     * start it again and again.
     */
    private fun ended(instance: LeanInstance): ApiError? {
        val process = instance.process
        // Lean's output ends a moment before the process is seen to end: a check that failed
        // because of it must wait for the end, which may block the game, as well
        if (instance.status != "exited" && process?.isAlive != false && instance.lsp?.closed != true) return null
        instance.error?.let { return it }
        // a process that has just ended: first its end is recorded, which may block the game
        if (process != null) {
            try {
                instance.exitRecorded.get(5, TimeUnit.SECONDS)
            } catch (_: Exception) {}
        }
        synchronized(lifecycle) {
            if (instance.game.id in blocked) return StoppedRepeatedlyException(stoppedRepeatedlyMessage())
        }
        return InstanceGoneException()
    }

    // ---- proof checks (proofCheck.ts) ----

    fun check(instance: LeanInstance, input: JSONObject): JSONObject {
        ended(instance)?.let { throw it }
        val timedOut = AtomicBoolean(false)
        val f = scheduleCheck(
            instance,
            task = { checkAux(instance, input, timedOut) },
            // the check may still be talking to Lean: end the instance, so that no later check
            // shares a document with it; the client starts a new one (404)
            onTimeout = {
                timedOut.set(true)
                Log.w(TAG, "check timed out: stopping instance ${instance.id}")
                stop(instance.id)
            },
        )
        val result = try {
            f.get()
        } catch (e: ExecutionException) {
            val cause = e.cause ?: e
            // 409, 504 and installation errors as they are; a process that ended as `ended` says
            throw when (cause) {
                is InstanceGoneException -> ended(instance) ?: cause
                is ApiError -> cause
                else -> ended(instance) ?: cause
            }
        }
        val tactics = input.optJSONArray("tactics")?.let { a -> (0 until a.length()).map { a.optString(it) } }
        val checked = hook("loseError")?.let { CheckResults.loseError(result, it) } ?: result
        return CheckResults.explainSilentStop(CheckResults.dropDuplicates(checked), tactics ?: emptyList(),
            stoppedMessage(input.optString("language", "en")))
    }

    /** The document that checks [tactics] in a level, see [GameDocuments] */
    private fun levelDoc(
        instance: LeanInstance, world: String, level: Int, difficulty: Int, inventory: JSONArray, tactics: JSONArray,
    ): LevelDoc {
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
        val (key, file) = documents.getOrPut(instance.game.dir.path) { GameDocuments(instance.game.dir) }
            .documentFor(originalContent, sourceFile)
        return LevelDoc(key, "file://" + file.absolutePath, "$header$tacticBlock\n", header.split("\n").size - 1,
            gameName, steps.map { it.size })
    }

    private fun checkAux(instance: LeanInstance, input: JSONObject, timedOut: AtomicBoolean): JSONObject {
        val world = input.getString("world")
        val level = input.getInt("level")
        val doc = levelDoc(
            instance, world, level, input.optInt("difficulty", 2),
            input.optJSONArray("inventory") ?: JSONArray(), input.optJSONArray("tactics") ?: JSONArray(),
        )
        val params = JSONObject()
            .put("gameId", doc.gameName)
            .put("worldId", world)
            .put("levelId", level)
            .put("proofStartLine", doc.proofStartLine)
            .put("stepLines", JSONArray(doc.stepLines))
            .put("hovers", input.optBoolean("hovers", false))
        val slow = hook("slowCheck")
        // a Lean worker that crashed or exited is replaced by a fresh document, once
        for (attempt in 0..1) {
            if (timedOut.get()) throw CheckTimeoutException()
            ended(instance)?.let { throw it }
            val lsp = lspOf(instance)
            var open: OpenDoc? = null
            try {
                open = syncDoc(instance, doc)
                // test hook: wait for a version of the document that never comes, i.e. on Lean
                val slowNow = slow != null && input.optJSONArray("tactics")?.toString()?.contains(slow) == true
                val version = if (slowNow) open.version + 1_000_000 else open.version
                await(lsp.request("textDocument/waitForDiagnostics", JSONObject().put("uri", doc.uri).put("version", version)))
                val position = JSONObject().put("line", doc.proofStartLine).put("character", 0)
                val session = await(lsp.request("\$/lean/rpc/connect", JSONObject().put("uri", doc.uri))) as JSONObject
                val result = await(
                    lsp.request(
                        "\$/lean/rpc/call",
                        JSONObject()
                            .put("textDocument", JSONObject().put("uri", doc.uri))
                            .put("position", position)
                            .put("sessionId", session.get("sessionId"))
                            .put("method", "Game.checkProof")
                            .put("params", params),
                    ),
                )
                return result as? JSONObject ?: throw IOException("unexpected check result")
            } catch (e: Exception) {
                // start over with a fresh file worker on the next check
                closeDoc(instance, doc.key, open)
                if (e.message?.contains("No RPC method 'Game.checkProof'") == true) {
                    throw IOException("Could not load the imports of the level. Is the game fully built?", e)
                }
                val workerGone = e is LspConnection.LspError && (e.code == WORKER_EXITED || e.code == WORKER_CRASHED)
                if (attempt == 0 && workerGone) {
                    Log.w(TAG, "Lean worker of ${doc.uri} ended (${e.message}); checking again")
                    continue
                }
                throw e
            }
        }
        throw IllegalStateException("unreachable")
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

    /** Runs the queued check, else the pending preparation, else frees the slot */
    private fun releaseSlot(instance: LeanInstance) {
        synchronized(instance.slotLock) {
            val next = instance.queued
            instance.queued = null
            val prepare = instance.pendingPrepare
            when {
                next != null -> runCheck(instance, next)
                prepare != null -> {
                    instance.pendingPrepare = null
                    runPrepare(instance, prepare.first, prepare.second)
                }
                else -> instance.running = false
            }
        }
    }

    private fun runCheck(instance: LeanInstance, check: QueuedCheck) {
        // who answers: the check (CHECKED) or its timer (TIMED_OUT), whichever comes first
        val state = AtomicInteger(RUNNING)
        val timer = AtomicReference<ScheduledFuture<*>?>(null)
        workers.execute {
            // the timeout covers the check, not installing the libraries and starting Lean;
            // a stop or a failed installation ends this wait
            try {
                instance.lspReady.get()
            } catch (e: ExecutionException) {
                check.result.completeExceptionally(e.cause ?: e)
                releaseSlot(instance)
                return@execute
            }
            timer.set(scheduler.schedule({
                if (state.compareAndSet(RUNNING, TIMED_OUT)) {
                    // answer 504, end the instance, and only then let the next check run (it finds
                    // the instance ended); the check's own outcome, e.g. of Lean being killed, is
                    // dropped
                    check.result.completeExceptionally(CheckTimeoutException())
                    try { check.onTimeout() } catch (_: Exception) {}
                    releaseSlot(instance)
                }
            }, checkTimeoutMs, TimeUnit.MILLISECONDS))
            val outcome = try {
                Result.success(check.task())
            } catch (e: Throwable) {
                Result.failure(e)
            }
            if (state.compareAndSet(RUNNING, CHECKED)) {
                timer.get()?.cancel(false)
                outcome.fold({ check.result.complete(it) }, { check.result.completeExceptionally(it) })
                releaseSlot(instance)
            }
        }
    }

    // ---- loading a level ahead of time ----

    /**
     * Opens the document of a level ahead of time, so that Lean loads its imports while the
     * player reads, e.g. a world's introduction or the current level. Returns at once. It waits
     * until no check runs or waits (the latest request replaces an older one), then holds the
     * check slot for a moment: a check that comes meanwhile waits for it. It opens a document
     * only if none checks levels with the same imports yet and the device has memory for one more
     * Lean worker, and changes or closes no document a check uses. Failures are only logged.
     */
    fun prepare(instance: LeanInstance, world: String, level: Int) {
        ended(instance)?.let { throw it }
        synchronized(instance.slotLock) {
            if (instance.running) {
                instance.pendingPrepare = world to level
                return
            }
            instance.running = true
            runPrepare(instance, world, level)
        }
    }

    private fun runPrepare(instance: LeanInstance, world: String, level: Int) {
        workers.execute {
            try {
                if (maxDocs() >= 2) {
                    instance.lspReady.get()
                    val waiting = synchronized(instance.slotLock) { instance.queued != null }
                    if (!waiting && ended(instance) == null) {
                        openAhead(instance, levelDoc(instance, world, level, 2, JSONArray(), JSONArray()))
                    }
                }
            } catch (e: Exception) {
                Log.i(TAG, "preparing $world/$level: ${e.message}")
            } finally {
                releaseSlot(instance)
            }
        }
    }

    private fun openAhead(instance: LeanInstance, doc: LevelDoc) {
        synchronized(instance.openDocs) {
            val docs = instance.openDocs
            if (docs.containsKey(doc.key) || maxDocs() < 2) return
            // room for it, never by closing the document a check used most recently
            val foreground = docs.values.lastOrNull { !it.speculative }
            while (docs.size >= maxDocs()) closeLocked(instance, docs.values.firstOrNull { it !== foreground } ?: return)
            val d = OpenDoc(doc.key, doc.uri, 1, doc.text).apply { speculative = true }
            openLsp(instance, d)
            docs[doc.key] = d
        }
        Log.i(TAG, "opened ${doc.uri} ahead of time")
    }

    // ---- documents ----

    /** Documents kept open: two when memory allows (the current one and one more), else one */
    private fun maxDocs(): Int = hook("maxDocs")?.toIntOrNull()?.coerceAtLeast(1) ?: if (memoryOk()) 2 else 1

    private fun lspOf(instance: LeanInstance): LspConnection =
        instance.lsp ?: throw IOException("Lean server is not running")

    private fun openLsp(instance: LeanInstance, d: OpenDoc) {
        lspOf(instance).notify(
            "textDocument/didOpen",
            JSONObject()
                .put("textDocument", JSONObject().put("uri", d.uri).put("languageId", "lean4").put("version", d.version).put("text", d.text))
                // never build anything: the game ships fully built
                .put("dependencyBuildMode", "never"),
        )
    }

    /** Closes the document of [key], if it is still [expected] (any, if null) */
    private fun closeDoc(instance: LeanInstance, key: String, expected: OpenDoc?) {
        synchronized(instance.openDocs) {
            val d = instance.openDocs[key] ?: return
            if (expected != null && d !== expected) return
            closeLocked(instance, d)
        }
    }

    /**
     * Forgets [d] and tells Lean, under the documents' lock like every didOpen and didChange, so
     * that Lean gets them in the order of the changes to [LeanInstance.openDocs]
     */
    private fun closeLocked(instance: LeanInstance, d: OpenDoc) {
        instance.openDocs.remove(d.key)
        instance.processing.remove(d.uri)
        try {
            lspOf(instance).notify("textDocument/didClose", JSONObject().put("textDocument", JSONObject().put("uri", d.uri)))
        } catch (_: Exception) {}
    }

    /** Puts [doc]'s text into its open document, or opens it; closes the least recently used beyond [maxDocs] */
    private fun syncDoc(instance: LeanInstance, doc: LevelDoc): OpenDoc {
        synchronized(instance.openDocs) {
            val docs = instance.openDocs
            var d = docs[doc.key]
            if (d == null) {
                d = OpenDoc(doc.key, doc.uri, 1, doc.text)
                openLsp(instance, d)
            } else if (d.text != doc.text) {
                d.version++
                d.text = doc.text
                lspOf(instance).notify(
                    "textDocument/didChange",
                    JSONObject()
                        .put("textDocument", JSONObject().put("uri", d.uri).put("version", d.version))
                        .put("contentChanges", JSONArray().put(JSONObject().put("text", doc.text))),
                )
            }
            d.speculative = false
            docs.remove(doc.key)
            docs[doc.key] = d
            // the least recently used; never `d`, the last one
            while (docs.size > maxDocs()) closeLocked(instance, docs.values.first())
            return d
        }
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
        const val IDLE_MS = 10 * 60_000L
        const val MAX_DEATHS = 3
        const val DEATH_WINDOW_MS = 10 * 60_000L
        private const val RUNNING = 0
        private const val CHECKED = 1
        private const val TIMED_OUT = 2
        /** Lean's LSP error codes for a request whose file worker exited or crashed */
        const val WORKER_EXITED = -32901
        const val WORKER_CRASHED = -32902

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
