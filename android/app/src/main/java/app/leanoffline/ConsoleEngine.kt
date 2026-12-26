package app.leanoffline

import android.util.Log
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.io.FileOutputStream
import java.io.IOException
import java.util.concurrent.CompletableFuture
import java.util.concurrent.ExecutionException
import java.util.concurrent.Executors
import java.util.concurrent.ScheduledFuture
import java.util.concurrent.TimeUnit

/**
 * The Lean console (IMPLEMENTATION.md, "Lean console"): a [ConsoleSession] checked by a Lean
 * of its own, apart from the games'. One per process; [ConsoleActivity] attaches to it.
 *
 * Its Lean is the file worker of the console's document (`lean --worker`, what Lean's server
 * starts for each document), spoken to directly: Lean's server would start a worker that
 * crashed again on the next edit, with the whole document, which checks the commands again
 * without Continue. Without the server, the end of the worker is the end of the console's Lean.
 *
 * Lean checks only what the player asks for: Run appends a command; Continue checks the saved
 * commands again once Lean was started anew (the app was killed, Stop, a new header, Lean ended
 * while the console was not used), since checking a command can run code (`#eval`). A command is
 * `checked` while the Lean that runs has it in its document, with its answer from that Lean.
 *
 * Concurrency: every change of the session and of the state is made under [lock], and saved
 * before the lock is released. Talking to Lean happens on [worker], one request after the other,
 * without the lock. Stop (and Undo or Reset while Lean checks) ends Lean at once from any thread,
 * which ends the worker's wait. A request is numbered ([op]); Stop, a new request and the end of
 * Lean make the number void, so that what the worker or a timer does for an earlier one (an
 * installation that ends, an answer, a timeout) changes nothing: it neither starts Lean nor
 * overwrites a newer state. Each started Lean is an object of its own ([Lean]); its answers count
 * only while it is the current one and for its current document version.
 */
class ConsoleEngine(
    private val sessionFile: File,
    /** Lean's working directory: the root of the document's module name, no lakefile */
    private val workDir: File,
    /**
     * starts Lean's file worker for the document URI in [workDir], with the libraries of the game
     * (`owner/repo`), or the console's if it is null; throws an IOException if there is no such game
     */
    private val startLean: (File, String, String?) -> Process,
    private val logStderr: (Process) -> Unit = {},
    /** installs the libraries of the game or the console's (a header with imports needs them all), (done, total) bytes */
    private val installLibraries: (String?, (Long, Long) -> Unit) -> CompletableFuture<Unit>,
    /** (compressed, unpacked) bytes of the libraries of the game or the console's not installed yet */
    private val missingLibraries: (String?) -> Pair<Long, Long> = { 0L to 0L },
    private val timeoutMs: Long = TIMEOUT_MS,
    private val idleMs: Long = IDLE_MS,
    private val now: () -> Long = System::currentTimeMillis,
) {
    private inner class Lean(val process: Process) {
        lateinit var lsp: LspConnection
        var version = 0
        /** ended by the console itself (Stop, a new header, not used): not a crash */
        @Volatile var ended = false
        /** the last diagnostics Lean published: (version, diagnostics) */
        var diagnostics: Pair<Int, JSONArray>? = null
        @Volatile var headerLoaded = false
        /** Lean reported that it cannot process the header (fileProgress kind 2, fatalError) */
        @Volatile var headerFatal = false
    }

    private val lock = Any()
    private val worker = Executors.newSingleThreadExecutor { Thread(it, "console-lean").apply { isDaemon = true } }
    private val scheduler = Executors.newSingleThreadScheduledExecutor { Thread(it, "console-timer").apply { isDaemon = true } }

    // all guarded by [lock]
    private var loaded: ConsoleSession? = null
    private var lean: Lean? = null
    /** off (not started), installing, starting, loading (the header), ready, stopped (not started by itself) */
    private var phase = "off"
    private var install: Pair<Long, Long>? = null
    /** why Lean is stopped or could not be started: storage, install, start, header, header-crash, header-timeout */
    private var error: JSONObject? = null
    /** what the player asked for and Lean still does: run, continue, edit (Undo, Reset) */
    private var busy: String? = null
    private var busySince = 0L
    private var op = 0
    private var timer: ScheduledFuture<*>? = null
    private var noteId = 0
    private var note: JSONObject? = null
    private var returned: JSONObject? = null
    private var visible = 0
    private var hiddenSince = now()
    private var listener: ((JSONObject) -> Unit)? = null
    /** [missingLibraries] of the console, read again after an installation and when the console is shown */
    private var missing: Pair<Long, Long>? = null
    /** why the session could not be saved the last time, if it could not */
    private var saveError: String? = null

    init {
        scheduler.scheduleWithFixedDelay({ idleCheck() }, 30, 30, TimeUnit.SECONDS)
    }

    /** The session, read from its file once per process */
    private val session: ConsoleSession
        get() = loaded ?: load().also { loaded = it }

    private fun load(): ConsoleSession = try {
        if (sessionFile.isFile) ConsoleSession.fromJson(JSONObject(sessionFile.readText())) else ConsoleSession()
    } catch (e: Exception) {
        Log.w(TAG, "could not read the saved session", e)
        ConsoleSession()
    }

    /** Saves the session (atomically); a failure is shown ([saveError]) and returned */
    private fun saveLocked(): Boolean = try {
        sessionFile.parentFile?.mkdirs()
        val tmp = File(sessionFile.path + ".tmp")
        FileOutputStream(tmp).use { it.write(session.toJson().toString().toByteArray(Charsets.UTF_8)); it.fd.sync() }
        if (!tmp.renameTo(sessionFile)) throw IOException("could not write $sessionFile")
        saveError = null
        true
    } catch (e: IOException) {
        Log.e(TAG, "could not save the session", e)
        saveError = e.message ?: e.javaClass.simpleName
        false
    }

    // ---- the page ----

    /** Receives the state after every change, on any thread; null detaches */
    fun setListener(l: ((JSONObject) -> Unit)?) = synchronized(lock) { listener = l }

    /** Detaches [l] if it is still the listener (a newer screen may have attached meanwhile) */
    fun detach(l: (JSONObject) -> Unit) = synchronized(lock) { if (listener === l) listener = null }


    private fun pushLocked() {
        listener?.invoke(stateLocked())
    }

    fun state(): JSONObject = synchronized(lock) { stateLocked() }

    private var revision = 0L

    private fun stateLocked(): JSONObject {
        val s = session
        val (size, unpacked) = missing ?: missingLibraries(null).also { missing = it }
        return JSONObject()
            // increases with every state: the page keeps the newest it got
            .put("rev", ++revision)
            .put("id", s.id)
            .put("started", s.started)
            .put("updated", s.updated)
            .put("game", s.game ?: JSONObject.NULL)
            .put("origin", s.origin ?: JSONObject.NULL)
            .put("header", s.header)
            .put("headerAnswer", s.headerAnswer?.let { a -> JSONArray(a.map { it.toJson() }) } ?: JSONObject.NULL)
            .put("commands", JSONArray(s.commands.map { c ->
                JSONObject().put("text", c.text).put("checked", c.checked).put("unconfirmed", c.unconfirmed).put("setup", c.setup)
                    .put("answer", c.answer?.let { a -> JSONArray(a.map { it.toJson() }) } ?: JSONObject.NULL)
            }))
            .put("history", JSONArray(s.history))
            .put("draft", s.draft)
            .put("phase", phase)
            .put("install", install?.let { JSONObject().put("done", it.first).put("total", it.second) } ?: JSONObject.NULL)
            .put("error", error ?: JSONObject.NULL)
            .put("busy", busy ?: JSONObject.NULL)
            .put("busyFor", if (busy != null) now() - busySince else 0)
            .put("waiting", busy == null && s.commands.any { !it.checked })
            .put("note", note ?: JSONObject.NULL)
            .put("returned", returned ?: JSONObject.NULL)
            .put("missing", JSONObject().put("size", size).put("unpacked", unpacked))
            .put("saveError", saveError ?: JSONObject.NULL)
    }

    /**
     * The console is shown: Lean is started with the header, unless it was stopped. While the
     * page still loads ([start] false) Lean waits for it: the page may open another session.
     */
    fun shown(start: Boolean = true) = synchronized(lock) {
        visible++
        missing = null
        if (start) ready() else pushLocked()
    }

    /** The page goes on with the session: Lean is started with its header, unless it was stopped */
    fun ready() = synchronized(lock) {
        if (lean == null && phase == "off" && busy == null) startHeaderLocked()
        pushLocked()
    }

    fun hidden() = synchronized(lock) {
        visible = maxOf(0, visible - 1)
        if (visible == 0) hiddenSince = now()
    }

    /** The text in the input, saved with the session */
    fun setDraft(text: String) = synchronized(lock) {
        if (session.draft != text) {
            session.draft = text
            changedLocked()
            saveLocked()
        }
    }

    /** The session as saved, for the progress file */
    fun saved(): JSONObject = synchronized(lock) { session.toJson() }

    // ---- the player's requests ----

    /**
     * Another session instead of this one, which the page has put into its history: a new one, with
     * the code of a lesson or a level, which is checked at once with [run], or an old one, whose
     * commands wait for Continue. What was entered (▲) stays. If it cannot be saved, nothing
     * changes (507).
     */
    fun open(json: JSONObject, run: Boolean, start: Boolean = true) = synchronized(lock) {
        val old = session
        val s = ConsoleSession.fromJson(json)
        ConsoleSession.headerProblem(s.header)?.let { throw ApiError(400, it) }
        s.history.clear()
        s.history += old.history
        loaded = s
        if (!saveLocked()) {
            loaded = old
            pushLocked()
            throw ApiError(507, "Could not save the session: $saveError")
        }
        note = null
        returned = null
        error = null
        // the running Lean stays if it has the same imports and libraries and does nothing
        if (busy == null && s.header == old.header && s.game == old.game && lean?.headerLoaded == true) {
            s.headerAnswer = old.headerAnswer
        } else {
            finishLocked()
            op++
            endLeanLocked()
            install = null
            phase = "off"
        }
        if (run && s.commands.isNotEmpty()) {
            val id = beginLocked("continue")
            val n = s.commands.size
            worker.execute { check(id, n) }
        } else if (lean == null && start) startHeaderLocked()
        pushLocked()
    }

    /** Forgets the session (an import that replaces the progress): an empty one instead of it */
    fun clear() = open(ConsoleSession().toJson(), run = false, start = false)

    private fun changedLocked() {
        session.updated = maxOf(now(), session.started)
    }

    fun run(text: String) = synchronized(lock) {
        val t = ConsoleSession.normalize(text)
        if (t.isEmpty()) throw ApiError(400, "Nothing to run")
        // Lean would read these at the start of the document as part of its header
        ConsoleSession.headerKeyword(t)?.let { throw ApiError(400, "$it belongs in the imports, not in a command") }
        if (busy != null) throw ApiError(409, "Lean is busy")
        if (session.commands.any { !it.checked }) throw ApiError(409, "Continue first")
        val draft = session.draft
        session.remember(t)
        session.commands += ConsoleCommand(t)
        session.draft = ""
        changedLocked()
        // a command runs only once it is saved
        if (!saveLocked()) {
            session.commands.removeAt(session.commands.size - 1)
            session.draft = draft
            pushLocked()
            throw ApiError(507, "Could not save the session: $saveError")
        }
        val id = beginLocked("run")
        val n = session.commands.size
        worker.execute { check(id, n) }
        pushLocked()
    }

    fun continueSession() = synchronized(lock) {
        if (busy != null) throw ApiError(409, "Lean is busy")
        if (session.commands.all { it.checked }) return@synchronized
        val id = beginLocked("continue")
        val n = session.commands.size
        worker.execute { check(id, n) }
        pushLocked()
    }

    /**
     * Ends Lean. A command that ran is removed and goes back to the player: to the input if it
     * is empty, and it is in the history; Lean starts again with the header. After Stop during
     * Continue every command stays, waiting for Continue (which one did not end is unknown).
     */
    fun stop() = synchronized(lock) {
        when (busy) {
            "run", "continue", "edit" -> abortLocked("stopped", handBack = busy == "run", restart = true)
            else -> {
                // also a start that is still installing or starting: its request becomes void
                op++
                endLeanLocked()
                install = null
                phase = "stopped"
            }
        }
        pushLocked()
    }

    /** Starts Lean with the header after it was stopped or could not start */
    fun start() = synchronized(lock) {
        if (lean == null && busy == null && phase in setOf("off", "stopped")) startHeaderLocked()
        pushLocked()
    }

    /** Removes the last command. Lean may not interrupt a command it checks: then Lean is ended, as Stop does. */
    fun undo() = synchronized(lock) {
        val s = session
        when {
            busy == "run" -> abortLocked(null, handBack = false, restart = true) // removes it
            busy == "continue" -> {
                abortLocked(null, handBack = false, restart = true)
                s.commands.removeLastOrNull()
            }
            busy != null -> throw ApiError(409, "Lean is busy")
            s.commands.isEmpty() -> {}
            // only the saved commands change
            lean == null || s.commands.any { !it.checked } -> s.commands.removeAt(s.commands.size - 1)
            else -> {
                s.commands.removeAt(s.commands.size - 1)
                val id = beginLocked("edit")
                val n = s.commands.size
                worker.execute { check(id, n) }
            }
        }
        changedLocked()
        saveLocked()
        pushLocked()
    }

    /**
     * Takes the last command back, for the player to change it and run it again: it is removed
     * (as Undo does when Lean is not busy) and its text becomes the draft, saved with the
     * removal before Lean sees it; if the session cannot be saved, nothing changes (507).
     * Returns the text.
     */
    fun edit(): String = synchronized(lock) {
        val s = session
        if (busy != null) throw ApiError(409, "Lean is busy")
        val c = s.commands.lastOrNull() ?: throw ApiError(409, "No command to edit")
        val draft = s.draft
        s.commands.removeAt(s.commands.size - 1)
        s.draft = c.text
        changedLocked()
        if (!saveLocked()) {
            s.commands += c
            s.draft = draft
            pushLocked()
            throw ApiError(507, "Could not save the session: $saveError")
        }
        // with saved commands waiting for Continue only the session changes
        if (lean != null && s.commands.none { !it.checked }) {
            val id = beginLocked("edit")
            val n = s.commands.size
            worker.execute { check(id, n) }
        }
        pushLocked()
        c.text
    }

    fun reset() = synchronized(lock) {
        val s = session
        when {
            busy == "run" || busy == "continue" -> {
                abortLocked(null, handBack = false, restart = true)
                s.commands.clear()
            }
            busy != null -> throw ApiError(409, "Lean is busy")
            lean != null && s.commands.any { it.checked } -> {
                s.commands.clear()
                val id = beginLocked("edit")
                worker.execute { check(id, 0) }
            }
            else -> s.commands.clear()
        }
        changedLocked()
        saveLocked()
        pushLocked()
    }

    /**
     * A new header: Lean starts anew with it; the commands wait for Continue. Without [keepGame]
     * the session has the console's libraries from now on, not a game's.
     */
    fun setHeader(text: String, keepGame: Boolean = true) = synchronized(lock) {
        if (busy != null) throw ApiError(409, "Lean is busy")
        ConsoleSession.headerProblem(text)?.let { throw ApiError(400, it) }
        val s = session
        val h = ConsoleSession.normalize(text)
        val game = if (keepGame) s.game else null
        if (h != s.header || game != s.game || lean == null) {
            op++
            endLeanLocked()
            s.header = h
            s.headerAnswer = null
            s.game = game
            changedLocked()
            saveLocked()
            startHeaderLocked()
        }
        pushLocked()
    }

    /** Ends Lean and the engine's threads (tests) */
    internal fun close() {
        synchronized(lock) {
            op++
            finishLocked()
            endLeanLocked()
            listener = null
        }
        worker.shutdownNow()
        scheduler.shutdownNow()
    }

    /** The session as a `.lean` file */
    fun export(): String = synchronized(lock) { session.export() }

    /** The system is low on memory: Lean is ended if it is not checking and the console is not shown */
    fun trim() = synchronized(lock) {
        if (busy == null && visible == 0 && (lean != null || phase in setOf("installing", "starting", "loading"))) {
            Log.i(TAG, "low memory: ending the console's Lean")
            // a start that waits for an installation becomes void too (the installation goes on)
            op++
            endLeanLocked()
            install = null
            phase = "off"
            pushLocked()
        }
    }

    private fun idleCheck() = synchronized(lock) {
        if (busy == null && visible == 0 && lean != null && now() - hiddenSince > idleMs) {
            Log.i(TAG, "the console is not used: ending its Lean")
            op++
            endLeanLocked()
            phase = "off"
            pushLocked()
        }
    }

    // ---- Lean ----

    private fun beginLocked(kind: String): Int {
        busy = kind
        busySince = now()
        timer?.cancel(false)
        timer = null
        return ++op
    }

    /** The deadline of request [id], from when Lean is ready for it (installing is not counted) */
    private fun armLocked(id: Int) {
        timer?.cancel(false)
        timer = scheduler.schedule({
            synchronized(lock) {
                if (op == id && busy != null) {
                    Log.w(TAG, "no answer after ${timeoutMs}ms: ending Lean")
                    abortLocked("timeout", handBack = busy == "run", restart = true)
                    pushLocked()
                }
            }
        }, timeoutMs, TimeUnit.MILLISECONDS)
    }

    private fun finishLocked() {
        busy = null
        timer?.cancel(false)
        timer = null
    }

    private fun noteLocked(kind: String, detail: String? = null) {
        note = JSONObject().put("id", ++noteId).put("kind", kind).apply { detail?.let { put("detail", it) } }
    }

    /** The command that ran goes back to the player: to the draft if it is empty (it is in the history) */
    private fun handBackLocked() {
        val s = session
        if (s.commands.isEmpty() || s.commands.last().checked) return
        val c = s.commands.removeAt(s.commands.size - 1)
        s.remember(c.text)
        if (s.draft.isBlank()) s.draft = c.text
        returned = JSONObject().put("id", ++noteId).put("text", c.text)
    }

    /**
     * Ends what Lean does, and Lean ([kind]: the note for the player, if any). With [handBack] the
     * command that ran goes back to the player; Undo of it ([busy] `run` without [handBack])
     * removes it; Continue keeps every command.
     */
    private fun abortLocked(kind: String?, handBack: Boolean, restart: Boolean, detail: String? = null) {
        val s = session
        if (handBack) handBackLocked()
        else if (busy == "run" && s.commands.isNotEmpty() && !s.commands.last().checked) s.commands.removeAt(s.commands.size - 1)
        if (kind != null) noteLocked(kind, detail)
        finishLocked()
        op++
        endLeanLocked()
        saveLocked()
        if (restart) startHeaderLocked()
    }

    /** Ends Lean (if any): the commands wait for Continue */
    private fun endLeanLocked() {
        session.commands.forEach { it.checked = false }
        val l = lean ?: return
        lean = null
        l.ended = true
        l.process.destroy()
        scheduler.schedule({ if (l.process.isAlive) l.process.destroyForcibly() }, 3, TimeUnit.SECONDS)
    }

    /** Starts Lean with the header only (installing the libraries first if it imports anything) */
    private fun startHeaderLocked() {
        phase = "starting"
        error = null
        val id = op
        worker.execute { leanFor(id) {} }
    }

    /** The request [id] cannot be done: Lean could not be prepared */
    private fun failLocked(id: Int, err: JSONObject?) {
        if (op != id) return
        if (busy == "run") handBackLocked()
        finishLocked()
        op++
        phase = "stopped"
        error = err
        saveLocked()
        pushLocked()
    }

    /**
     * Runs [then] on the worker with Lean, its header loaded, for request [id]: starts Lean if
     * needed, after installing the console's libraries if the header imports anything. The
     * worker does not wait for the installation (a later request may need no libraries): it
     * goes on once the installation ends, if the request is still valid. Does nothing if the
     * request becomes void, and ends the request if Lean cannot be prepared.
     */
    private fun leanFor(id: Int, installed: Boolean = false, then: (Lean) -> Unit) {
        val ready: Lean?
        val header: String
        val game: String?
        synchronized(lock) {
            if (op != id) return
            ready = lean?.takeIf { it.headerLoaded }
            header = session.header
            game = session.game
        }
        if (ready != null) return then(ready)
        if (!installed && ConsoleSession.imports(header) && missingLibraries(game).first > 0) {
            synchronized(lock) {
                if (op != id) return
                phase = "installing"
                install = 0L to 0L
                pushLocked()
            }
            installLibraries(game) { done, total ->
                synchronized(lock) { if (op == id && phase == "installing") { install = done to total; pushLocked() } }
            }.whenComplete { _, e ->
                val cause = (e as? java.util.concurrent.CompletionException)?.cause ?: (e as? ExecutionException)?.cause ?: e
                synchronized(lock) {
                    // the files changed whatever the request: the cache of what is missing is stale
                    missing = null
                    // a request that became void changes nothing else (a newer one may be installing)
                    if (op != id) return@whenComplete
                    install = null
                    if (cause != null) {
                        failLocked(id, if (cause is NotEnoughStorage) {
                            JSONObject().put("kind", "storage").put("needed", cause.needed).put("available", cause.available)
                        } else JSONObject().put("kind", "install").put("detail", cause.message ?: cause.javaClass.simpleName))
                        return@whenComplete
                    }
                }
                worker.execute { leanFor(id, installed = true, then) }
            }
            return
        }
        val l = startLocked(id) ?: return
        if (loadHeader(l)) then(l)
    }

    /** Starts Lean for request [id], if it is still valid */
    private fun startLocked(id: Int): Lean? = synchronized(lock) {
        install = null
        missing = null
        if (op != id) return null
        phase = "starting"
        pushLocked()
        val process = try {
            workDir.mkdirs()
            startLean(workDir, uri(), session.game)
        } catch (e: IOException) {
            Log.e(TAG, "could not start Lean", e)
            failLocked(id, JSONObject().put("kind", "start").put("detail", e.message ?: ""))
            return null
        }
        val l = Lean(process)
        l.lsp = LspConnection(process.inputStream, process.outputStream) { method, params -> notification(l, method, params) }
        lean = l
        logStderr(process)
        Thread({ val code = process.waitFor(); gone(l, "exit code $code") }, "console-lean-wait").apply { isDaemon = true }.start()
        l
    }

    /**
     * Opens the document with the header only and waits for Lean's answer to it, within its own
     * deadline. Whether Lean is ready for the commands: not if it ended meanwhile, or if the
     * header has an error (then Lean is ended and is not started again by itself).
     */
    private fun loadHeader(l: Lean): Boolean {
        val deadline = scheduler.schedule({
            synchronized(lock) {
                if (lean === l && !l.headerLoaded) {
                    Log.w(TAG, "the header did not load in ${timeoutMs}ms: ending Lean")
                    val busyId = op
                    endLeanLocked()
                    failLocked(busyId, JSONObject().put("kind", "header-timeout"))
                    phase = "stopped"
                    pushLocked()
                }
            }
        }, timeoutMs, TimeUnit.MILLISECONDS)
        try {
            // the worker reads `initialize` and then the document; it does not answer `initialize`
            l.lsp.request("initialize", JSONObject().put("processId", JSONObject.NULL).put("rootUri", JSONObject.NULL)
                .put("capabilities", JSONObject()))
            val doc = synchronized(lock) {
                if (lean !== l) return false
                phase = "loading"
                pushLocked()
                l.version = 1
                session.document(0)
            }
            l.lsp.notify("textDocument/didOpen", JSONObject()
                .put("textDocument", JSONObject().put("uri", uri()).put("languageId", "lean4").put("version", 1).put("text", doc))
                .put("dependencyBuildMode", "never"))
            await(l.lsp.request("textDocument/waitForDiagnostics", JSONObject().put("uri", uri()).put("version", 1)))
            synchronized(lock) {
                if (lean !== l) return false
                deadline.cancel(false)
                session.assign(diagnosticsOf(l, 1), 0)
                if (session.headerFailed || l.headerFatal) {
                    // e.g. an unknown module: no command can be checked with this header
                    endLeanLocked()
                    failLocked(op, JSONObject().put("kind", "header"))
                    phase = "stopped"
                    saveLocked()
                    pushLocked()
                    return false
                }
                l.headerLoaded = true
                phase = "ready"
                saveLocked()
                pushLocked()
            }
            return true
        } catch (e: Exception) {
            deadline.cancel(false)
            gone(l, e.message ?: e.javaClass.simpleName)
            return false
        }
    }

    /** Lean checks the header and the first [n] commands for request [id]; their answers replace the old ones */
    private fun check(id: Int, n: Int) = leanFor(id) { l ->
        val (version, doc) = synchronized(lock) {
            if (op != id || lean !== l) return@leanFor
            armLocked(id)
            l.version++
            l.version to session.document(n)
        }
        try {
            l.lsp.notify("textDocument/didChange", JSONObject()
                .put("textDocument", JSONObject().put("uri", uri()).put("version", version))
                .put("contentChanges", JSONArray().put(JSONObject().put("text", doc))))
            await(l.lsp.request("textDocument/waitForDiagnostics", JSONObject().put("uri", uri()).put("version", version)))
        } catch (e: Exception) {
            gone(l, e.message ?: e.javaClass.simpleName)
            return@leanFor
        }
        synchronized(lock) {
            if (op != id || lean !== l || l.version != version) return@leanFor
            session.assign(diagnosticsOf(l, version), n)
            finishLocked()
            saveLocked()
            pushLocked()
        }
    }

    /**
     * Lean ended, or its worker, without the console asking ([why]), e.g. out of memory. A
     * command that ran goes back to the player. Lean starts again with the header, unless it
     * ended while loading the header (it would again).
     */
    private fun gone(l: Lean, why: String) = synchronized(lock) {
        if (l.ended || lean !== l) return@synchronized
        Log.w(TAG, "Lean ended unexpectedly: $why")
        if (l.headerLoaded) {
            if (busy != null) abortLocked("crashed", handBack = busy == "run", restart = true, detail = why)
            else {
                noteLocked("crashed", why)
                op++
                endLeanLocked()
                startHeaderLocked()
            }
        } else {
            val busyId = op
            endLeanLocked()
            failLocked(busyId, JSONObject().put("kind", "header-crash").put("detail", why))
            phase = "stopped"
        }
        pushLocked()
    }

    private fun notification(l: Lean, method: String, params: JSONObject?) {
        if (params == null) return
        if (method == "\$/lean/fileProgress" && params.optJSONObject("textDocument")?.optString("uri") == uri()) {
            val ps = params.optJSONArray("processing") ?: return
            // kind 2, fatalError: Lean could not parse or import the header (its error is among the
            // diagnostics, which it publishes before it answers waitForDiagnostics). Once the
            // header is loaded the header does not change, so this should not come; if it does,
            // Lean cannot go on with the document and is ended, as when it crashes.
            if ((0 until ps.length()).any { ps.optJSONObject(it)?.optInt("kind", 1) == 2 }) {
                if (l.headerLoaded) gone(l, "fatal error") else l.headerFatal = true
            }
            return
        }
        if (method != "textDocument/publishDiagnostics" || params.optString("uri") != uri()) return
        val version = params.optInt("version", -1)
        synchronized(l) {
            if (version >= (l.diagnostics?.first ?: -1)) l.diagnostics = version to (params.optJSONArray("diagnostics") ?: JSONArray())
        }
    }

    /** Lean publishes a version's diagnostics before it answers `waitForDiagnostics` for it */
    private fun diagnosticsOf(l: Lean, version: Int): JSONArray = synchronized(l) {
        l.diagnostics?.takeIf { it.first == version }?.second ?: JSONArray()
    }

    private fun uri() = "file://" + File(workDir, "Console.lean").absolutePath

    private fun await(f: CompletableFuture<Any?>): Any? = try {
        f.get()
    } catch (e: ExecutionException) {
        throw e.cause ?: e
    }

    companion object {
        private const val TAG = "LeanConsole"
        /** no answer after this long ends Lean as Stop does (a cold `import Mathlib` takes about 50 s) */
        const val TIMEOUT_MS = 5 * 60_000L
        /** Lean is ended when the console has not been shown for this long */
        const val IDLE_MS = 10 * 60_000L

        @Volatile private var instance: ConsoleEngine? = null

        /** What a session's imports need: the bundles of its game, or the console's */
        private fun bundles(content: ContentStore, game: String?): List<String> =
            if (game == null) content.consoleBundles else content.game(game)?.bundles ?: emptyList()

        /** The process's console if it was opened (the app's low-memory handling) */
        fun peek(): ConsoleEngine? = instance

        /** The process-wide console */
        fun get(context: android.content.Context): ConsoleEngine = instance ?: synchronized(this) {
            instance ?: run {
                val app = context.applicationContext
                val content = ContentStore.get(app)
                val launcher = LeanLauncher.forApp(app)
                val dir = File(app.filesDir, "console")
                ConsoleEngine(
                    sessionFile = File(dir, "session.json"),
                    workDir = File(dir, "work"),
                    startLean = { wd, uri, id ->
                        if (id == null) launcher.start(wd, content.consoleLeanPath, worker = uri)
                        else {
                            val game = content.game(id) ?: throw IOException("the game $id is not in this app")
                            launcher.start(wd, game.leanPath, game.options, worker = uri)
                        }
                    },
                    logStderr = { p -> launcher.logStderr("console-${System.currentTimeMillis()}", p) },
                    // a key always comes with the same list of bundles
                    installLibraries = { id, progress ->
                        content.ensureBundles(if (id == null) "console" else "console $id", bundles(content, id), progress)
                    },
                    missingLibraries = { id ->
                        content.missing(bundles(content, id)).let { m -> m.sumOf { it.size } to m.sumOf { it.unpacked } }
                    },
                    timeoutMs = content.testHook("consoleTimeoutMs")?.toLongOrNull() ?: TIMEOUT_MS,
                )
            }.also { instance = it }
        }
    }
}
