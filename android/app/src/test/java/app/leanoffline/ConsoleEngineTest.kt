package app.leanoffline

import org.json.JSONArray
import org.json.JSONObject
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Assert.fail
import org.junit.Test
import java.io.ByteArrayInputStream
import java.io.File
import java.io.InputStream
import java.io.OutputStream
import java.nio.file.Files
import java.util.concurrent.CompletableFuture
import java.util.concurrent.CopyOnWriteArrayList
import java.util.concurrent.CountDownLatch
import java.util.concurrent.LinkedBlockingQueue
import java.util.concurrent.TimeUnit

/** One direction of a process's stdio, in memory */
private class Pipe {
    private val chunks = LinkedBlockingQueue<ByteArray>()
    private var current = ByteArray(0)
    private var pos = 0
    @Volatile private var closed = false

    val output = object : OutputStream() {
        override fun write(b: Int) = write(byteArrayOf(b.toByte()))
        override fun write(b: ByteArray, off: Int, len: Int) {
            if (closed) throw java.io.IOException("closed")
            chunks.put(b.copyOfRange(off, off + len))
        }
        override fun close() = this@Pipe.close()
    }

    val input = object : InputStream() {
        override fun read(): Int {
            val b = ByteArray(1)
            return if (read(b, 0, 1) < 0) -1 else b[0].toInt() and 0xff
        }
        override fun read(b: ByteArray, off: Int, len: Int): Int {
            while (pos >= current.size) {
                val c = chunks.take()
                if (c.isEmpty()) { chunks.put(c); return -1 } // closed
                current = c; pos = 0
            }
            val n = minOf(len, current.size - pos)
            System.arraycopy(current, pos, b, off, n)
            pos += n
            return n
        }
    }

    fun close() {
        if (!closed) { closed = true; chunks.put(ByteArray(0)) }
    }
}

/**
 * Lean's file worker as far as the console uses it (it does not answer `initialize`). A line
 * `#eval N` gets the information `N`, a line `#print "S"` the information `S` (the markers), a line with `error` an error, `import Bad` an error at the
 * header with a fatal error (as Lean reports an import that fails); after a line `crash-worker`
 * it reports a fatal error too; at a line `loop` Lean does not answer, at `crash` (or a header
 * with `Crash`) it ends.
 */
private class FakeLean : Process() {
    private val toLean = Pipe()
    private val fromLean = Pipe()
    private val exited = CountDownLatch(1)
    @Volatile private var code: Int? = null
    /** the texts of the document, in order */
    val texts = CopyOnWriteArrayList<String>()
    private var text = ""
    private var version = 0

    init {
        Thread({ serve() }, "fake-lean").apply { isDaemon = true }.start()
    }

    override fun getOutputStream(): OutputStream = toLean.output
    override fun getInputStream(): InputStream = fromLean.input
    override fun getErrorStream(): InputStream = ByteArrayInputStream(ByteArray(0))
    override fun waitFor(): Int { exited.await(); return code!! }
    override fun exitValue(): Int = code ?: throw IllegalThreadStateException()
    override fun destroy() = end(143)
    override fun isAlive() = code == null

    private fun end(c: Int) {
        synchronized(this) { if (code != null) return; code = c }
        fromLean.close()
        toLean.close()
        exited.countDown()
    }

    private fun send(msg: JSONObject) {
        val body = msg.toString().toByteArray()
        try {
            fromLean.output.write("Content-Length: ${body.size}\r\n\r\n".toByteArray() + body)
        } catch (_: java.io.IOException) {}
    }

    private fun serve() {
        val inp = toLean.input
        while (true) {
            var length = -1
            while (true) {
                val sb = StringBuilder()
                while (true) {
                    val c = inp.read()
                    if (c < 0) return
                    if (c == '\n'.code) break
                    sb.append(c.toChar())
                }
                val line = sb.toString().trimEnd('\r')
                if (line.isEmpty()) break
                if (line.startsWith("Content-Length:")) length = line.substringAfter(':').trim().toInt()
            }
            val body = ByteArray(length)
            var off = 0
            while (off < length) { val n = inp.read(body, off, length - off); if (n < 0) return; off += n }
            handle(JSONObject(String(body)))
        }
    }

    private fun handle(msg: JSONObject) {
        val params = msg.optJSONObject("params")
        when (msg.optString("method")) {
            "initialize" -> {}
            "textDocument/didOpen" -> {
                val d = params!!.getJSONObject("textDocument")
                text = d.getString("text"); version = d.getInt("version"); texts += text
            }
            "textDocument/didChange" -> {
                version = params!!.getJSONObject("textDocument").getInt("version")
                text = params.getJSONArray("contentChanges").getJSONObject(0).getString("text"); texts += text
            }
            "textDocument/waitForDiagnostics" -> {
                val lines = text.lines()
                if (lines.any { it == "crash" || (it.startsWith("import") && "Crash" in it) }) { end(1); return }
                if (lines.any { it == "loop" }) return // never answers
                val diags = JSONArray()
                lines.forEachIndexed { i, l ->
                    fun d(severity: Int, message: String) = diags.put(JSONObject().put("severity", severity).put("message", message)
                        .put("range", JSONObject().put("start", JSONObject().put("line", i).put("character", 0))
                            .put("end", JSONObject().put("line", i).put("character", l.length))))
                    if (l.startsWith("#eval ")) d(3, l.removePrefix("#eval "))
                    if (l.startsWith("#print \"")) d(3, l.removePrefix("#print \"").removeSuffix("\""))
                    if ("error" in l) d(1, "an error")
                    if (l == "import Bad") d(1, "unknown module prefix 'Bad'")
                }
                // a header that cannot be imported: Lean reports a fatal error, then its diagnostics
                if (lines.any { it == "import Bad" }) fatal(params!!.getString("uri"))
                send(JSONObject().put("jsonrpc", "2.0").put("method", "textDocument/publishDiagnostics")
                    .put("params", JSONObject().put("uri", params!!.getString("uri")).put("version", version).put("diagnostics", diags)))
                send(JSONObject().put("jsonrpc", "2.0").put("id", msg.get("id")).put("result", JSONObject()))
                if (lines.any { it == "crash-worker" }) {
                    // a fatal error after the header loaded (Lean reports none then; the console ends Lean)
                    Thread.sleep(50)
                    fatal(params.getString("uri"))
                }
            }
        }
    }

    /** `$/lean/fileProgress` with kind 2: Lean cannot process the document (its header) */
    private fun fatal(uri: String) {
        send(JSONObject().put("jsonrpc", "2.0").put("method", "\$/lean/fileProgress").put("params", JSONObject()
            .put("textDocument", JSONObject().put("uri", uri).put("version", version))
            .put("processing", JSONArray().put(JSONObject().put("kind", 2)
                .put("range", JSONObject().put("start", JSONObject().put("line", 0).put("character", 0))
                    .put("end", JSONObject().put("line", 0).put("character", 0)))))))
    }
}

class ConsoleEngineTest {
    private val dir: File = Files.createTempDirectory("console").toFile()
    private val sessionFile = File(dir, "session.json")
    private val leans = CopyOnWriteArrayList<FakeLean>()
    private var missing = 0L
    private var installs = 0
    /** the games (null: the console's own libraries) that Lean was started and libraries were installed for */
    private val games = CopyOnWriteArrayList<String?>()
    private val installed = CopyOnWriteArrayList<String?>()
    private var installResult: () -> CompletableFuture<Unit> = { CompletableFuture.completedFuture(Unit) }

    private val engines = CopyOnWriteArrayList<ConsoleEngine>()

    private fun engine(timeoutMs: Long = 60_000) = ConsoleEngine(
        sessionFile = sessionFile,
        workDir = File(dir, "work"),
        startLean = { _, _, game -> games += game; FakeLean().also { leans += it } },
        installLibraries = { game, progress -> installs++; installed += game; progress(1, 2); installResult().thenApply { missing = 0; Unit } },
        missingLibraries = { missing to missing * 3 },
        timeoutMs = timeoutMs,
    ).also { engines += it }

    /** The app is killed: its console ends without a word (the session file stays) */
    private fun kill(e: ConsoleEngine) {
        e.close()
        leans.forEach { it.destroy() }
        leans.clear()
    }

    @After
    fun cleanUp() {
        engines.forEach { it.close() }
        leans.forEach { it.destroy() }
        dir.deleteRecursively()
    }

    private fun ConsoleEngine.waitFor(what: String, timeoutMs: Long = 5000, ok: (JSONObject) -> Boolean): JSONObject {
        val end = System.currentTimeMillis() + timeoutMs
        while (System.currentTimeMillis() < end) {
            val s = state()
            if (ok(s)) return s
            Thread.sleep(10)
        }
        fail("$what: ${state().toString(1)}")
        throw IllegalStateException()
    }

    private fun ConsoleEngine.idle(): JSONObject = waitFor("idle") { it.optString("phase") == "ready" && it.isNull("busy") }

    private fun answers(s: JSONObject): List<List<String>?> {
        val cs = s.getJSONArray("commands")
        return (0 until cs.length()).map { i ->
            cs.getJSONObject(i).optJSONArray("answer")?.let { a -> (0 until a.length()).map { a.getJSONObject(it).getString("text") } }
        }
    }

    private fun checked(s: JSONObject): List<Boolean> {
        val cs = s.getJSONArray("commands")
        return (0 until cs.length()).map { cs.getJSONObject(it).getBoolean("checked") }
    }

    @Test
    fun runAppendsACommandAndLeanAnswersIt() {
        val e = engine()
        e.shown()
        e.idle()
        assertEquals(listOf(""), leans[0].texts)
        e.run("def a := 1")
        e.idle()
        e.run("#eval 42\r\n")
        val s = e.idle()
        assertEquals(listOf(emptyList(), listOf("42")), answers(s))
        assertEquals(listOf(true, true), checked(s))
        assertEquals("def a := 1\n\n${ConsoleSession.SEPARATOR}\n\n#eval 42\n", leans[0].texts.last())
        assertEquals(listOf(false, false), s.getJSONArray("commands").let { cs -> (0 until cs.length()).map { cs.getJSONObject(it).getBoolean("unconfirmed") } })
        assertEquals(listOf("def a := 1", "#eval 42"), s.getJSONArray("history").let { h -> (0 until h.length()).map { h.getString(it) } })
        assertFalse(s.getBoolean("waiting"))
        // saved before and after Lean's answer
        assertEquals(listOf("42"), answers(JSONObject().put("commands", JSONObject(sessionFile.readText()).getJSONArray("commands").let { cs ->
            JSONArray((0 until cs.length()).map { cs.getJSONObject(it).put("checked", false) })
        }))[1])
        try { e.run("  \n"); fail("an empty command runs") } catch (x: ApiError) { assertEquals(400, x.status) }
    }

    @Test
    fun stopEndsLeanAndGivesTheCommandBack() {
        val e = engine()
        e.shown(); e.idle()
        e.run("#eval 1"); e.idle()
        e.run("loop")
        e.waitFor("running") { it.optString("busy") == "run" && leans[0].texts.last().endsWith("loop\n") }
        try { e.run("#eval 2"); fail("a second command runs") } catch (x: ApiError) { assertEquals(409, x.status) }
        e.stop()
        val s = e.idle()
        assertFalse(leans[0].isAlive)
        assertEquals(2, leans.size)
        // the new Lean has the header only; the first command waits for Continue
        assertEquals(listOf(""), leans[1].texts)
        assertEquals("loop", s.getJSONObject("returned").getString("text"))
        assertEquals("stopped", s.getJSONObject("note").getString("kind"))
        // saved with the removal: in the input (it was empty) and in the history
        val saved = JSONObject(sessionFile.readText())
        assertEquals("loop", saved.getString("draft"))
        assertEquals("loop", saved.getJSONArray("history").let { it.getString(it.length() - 1) })
        assertEquals(1, saved.getJSONArray("commands").length())
        assertEquals(listOf(listOf("1")), answers(s))
        assertEquals(listOf(false), checked(s))
        assertTrue(s.getBoolean("waiting"))
        try { e.run("#eval 3"); fail("Run before Continue") } catch (x: ApiError) { assertEquals(409, x.status) }
        e.continueSession()
        val c = e.idle()
        assertEquals(listOf(true), checked(c))
        assertEquals("#eval 1\n", leans[1].texts.last())
    }

    @Test
    fun undoOfACommandThatRunsEndsLean() {
        val e = engine()
        e.shown(); e.idle()
        e.run("loop")
        e.waitFor("running") { leans[0].texts.last() == "loop\n" }
        e.undo()
        val s = e.idle()
        assertFalse(leans[0].isAlive)
        assertEquals(0, s.getJSONArray("commands").length())
        assertTrue(s.isNull("returned"))
        assertFalse(s.getBoolean("waiting"))
    }

    @Test
    fun editTakesTheLastCommandBackAsTheDraft() {
        val e = engine()
        e.shown(); e.idle()
        e.run("#eval 1"); e.idle()
        e.run("#eval 2"); e.idle()
        assertEquals("#eval 2", e.edit())
        val s = e.idle()
        assertEquals(listOf(listOf("1")), answers(s))
        assertEquals("#eval 2", s.getString("draft"))
        assertEquals("#eval 1\n", leans[0].texts.last())
        // saved with the removal
        val saved = JSONObject(sessionFile.readText())
        assertEquals("#eval 2", saved.getString("draft"))
        assertEquals(1, saved.getJSONArray("commands").length())
        e.run("#eval 3"); e.idle()
        assertEquals("", e.state().getString("draft"))
        // not while Lean checks, and not without a command
        e.run("loop")
        e.waitFor("running") { it.optString("busy") == "run" }
        try { e.edit(); fail("edit while busy") } catch (x: ApiError) { assertEquals(409, x.status) }
        e.undo(); e.idle()
        e.reset(); e.idle()
        try { e.edit(); fail("edit of nothing") } catch (x: ApiError) { assertEquals(409, x.status) }
    }

    @Test
    fun editOfASavedCommandChangesOnlyTheSession() {
        val e = engine()
        e.shown(); e.idle()
        e.run("#eval 1"); e.idle()
        e.run("#eval 2"); e.idle()
        kill(e)
        val e2 = engine()
        e2.shown()
        var s = e2.idle()
        assertTrue(s.getBoolean("waiting"))
        val before = leans[0].texts.size
        assertEquals("#eval 2", e2.edit())
        s = e2.idle()
        assertEquals(1, s.getJSONArray("commands").length())
        assertTrue(s.getBoolean("waiting"))
        assertEquals(before, leans[0].texts.size)
    }

    @Test
    fun editChangesNothingIfTheSessionCannotBeSaved() {
        val e = engine()
        e.shown(); e.idle()
        e.run("#eval 1"); e.idle()
        e.setDraft("#check Nat")
        val texts = leans[0].texts.size
        // the session cannot be written: its file's place is a folder
        sessionFile.delete()
        sessionFile.mkdirs()
        File(sessionFile, "x").writeText("")
        File(sessionFile.path + ".tmp").mkdirs()
        File(sessionFile.path + ".tmp", "x").writeText("")
        try { e.edit(); fail("edited unsaved") } catch (x: ApiError) { assertEquals(507, x.status) }
        val s = e.state()
        assertEquals(listOf(listOf("1")), answers(s))
        assertEquals(listOf(true), checked(s))
        assertEquals("#check Nat", s.getString("draft"))
        assertTrue(s.isNull("busy"))
        assertFalse(s.isNull("saveError"))
        assertEquals(texts, leans[0].texts.size)
    }

    @Test
    fun undoAndResetAreEditsOfTheDocument() {
        val e = engine()
        e.shown(); e.idle()
        e.run("#eval 1"); e.idle()
        e.run("#eval 2"); e.idle()
        e.undo()
        var s = e.idle()
        assertEquals(listOf(listOf("1")), answers(s))
        assertEquals("#eval 1\n", leans[0].texts.last())
        e.run("#eval 3"); e.idle()
        e.reset()
        s = e.idle()
        assertEquals(0, s.getJSONArray("commands").length())
        assertEquals("", leans[0].texts.last())
        assertEquals(1, leans.size)
    }

    @Test
    fun aSavedSessionWaitsForContinue() {
        kill(engine().apply { shown(); idle(); run("#eval 1"); idle(); run("#eval 2"); idle() })
        // the app was killed: a new engine opens the saved session
        val e = engine()
        e.shown()
        var s = e.idle()
        assertEquals(listOf(""), leans[0].texts)
        assertEquals(listOf(listOf("1"), listOf("2")), answers(s))
        assertEquals(listOf(false, false), checked(s))
        assertTrue(s.getBoolean("waiting"))
        // Undo only changes the saved commands
        e.undo()
        s = e.state()
        assertEquals(listOf(listOf("1")), answers(s))
        assertEquals(listOf(""), leans[0].texts)
        e.continueSession()
        s = e.idle()
        assertEquals(listOf(true), checked(s))
        assertEquals("#eval 1\n", leans[0].texts.last())
    }

    @Test
    fun aCrashGivesTheCommandBackAndStartsLeanAgain() {
        val e = engine()
        e.shown(); e.idle()
        e.run("crash")
        val s = e.waitFor("restarted") { leans.size == 2 && it.optString("phase") == "ready" && it.isNull("busy") }
        assertEquals("crashed", s.getJSONObject("note").getString("kind"))
        assertEquals("crash", s.getJSONObject("returned").getString("text"))
        assertEquals(0, s.getJSONArray("commands").length())
    }

    @Test
    fun aHeaderThatEndsLeanIsNotStartedAgainByItself() {
        val e = engine()
        e.shown(); e.idle()
        e.setHeader("import Crash")
        val s = e.waitFor("stopped") { it.optString("phase") == "stopped" }
        Thread.sleep(200)
        assertEquals(2, leans.size)
        assertEquals("header-crash", s.getJSONObject("error").getString("kind"))
        e.setHeader("")
        e.idle()
        assertEquals(3, leans.size)
    }

    @Test
    fun noAnswerInTimeEndsLeanAsStopDoes() {
        val e = engine(timeoutMs = 300)
        e.shown(); e.idle()
        e.run("loop")
        val s = e.waitFor("timeout") { leans.size == 2 && it.optString("phase") == "ready" && it.isNull("busy") }
        assertEquals("timeout", s.getJSONObject("note").getString("kind"))
        assertEquals("loop", s.getJSONObject("returned").getString("text"))
        assertFalse(leans[0].isAlive)
    }

    @Test
    fun aNewHeaderInstallsTheLibrariesAndTheCommandsWaitForContinue() {
        val e = engine()
        e.shown(); e.idle()
        e.run("#eval 1"); e.idle()
        missing = 1000
        e.setHeader("import Mathlib.Tactic\n")
        val s = e.idle()
        assertEquals(1, installs)
        assertEquals(2, leans.size)
        assertEquals(listOf("import Mathlib.Tactic\n"), leans[1].texts)
        assertEquals("import Mathlib.Tactic", s.getString("header"))
        assertTrue(s.getBoolean("waiting"))
        assertEquals(0L, s.getJSONObject("missing").getLong("size"))
        e.continueSession()
        e.idle()
        assertEquals("import Mathlib.Tactic\n\n#eval 1\n", leans[1].texts.last())
        // an import error goes to the header; no command is checked, Lean is ended
        e.setHeader("import Bad")
        val b = e.waitFor("header error") { it.optString("phase") == "stopped" }
        assertEquals("header", b.getJSONObject("error").getString("kind"))
        assertEquals("unknown module prefix 'Bad'", b.getJSONArray("headerAnswer").getJSONObject(0).getString("text"))
        assertEquals(listOf(false), checked(b))
        assertFalse(leans[2].isAlive)
        e.continueSession()
        val c = e.waitFor("header error again") { it.optString("phase") == "stopped" && it.isNull("busy") }
        assertEquals(listOf(false), checked(c))
        assertEquals(1, leans[3].texts.size)
        // only import lines and comments
        try { e.setHeader("import Mathlib.Tactic\n#eval 1"); fail("a command in the header") } catch (x: ApiError) { assertEquals(400, x.status) }
    }

    @Test
    fun aCommandCannotStartWithAnImport() {
        val e = engine()
        e.shown(); e.idle()
        for (t in listOf("import Mathlib", "-- first\nimport Mathlib", "/- a -/ prelude", "module")) {
            try { e.run(t); fail("run $t") } catch (x: ApiError) { assertEquals(400, x.status) }
        }
        assertEquals(0, e.state().getJSONArray("commands").length())
        e.run("#eval 1 -- import"); e.idle()
        assertEquals(1, e.state().getJSONArray("commands").length())
    }

    @Test
    fun notEnoughStorageIsAnErrorAndTheCommandGoesBack() {
        val e = engine()
        missing = 1000
        installResult = { CompletableFuture<Unit>().apply { completeExceptionally(NotEnoughStorage(5000, 100)) } }
        sessionFile.writeText(ConsoleSession("import Mathlib.Tactic").toJson().toString())
        e.shown()
        val s = e.waitFor("error") { it.optString("phase") == "stopped" && !it.isNull("error") }
        assertEquals("storage", s.getJSONObject("error").getString("kind"))
        assertEquals(5000L, s.getJSONObject("error").getLong("needed"))
        assertTrue(leans.isEmpty())
        // with storage, starting again works
        installResult = { CompletableFuture.completedFuture(Unit) }
        e.run("#eval 1")
        val r = e.idle()
        assertEquals(listOf(listOf("1")), answers(r))
    }

    @Test
    fun lowMemoryEndsLeanOnlyWhenTheConsoleIsNotShown() {
        val e = engine()
        e.shown(); e.idle()
        e.run("#eval 1"); e.idle()
        e.trim()
        assertTrue(leans[0].isAlive)
        e.hidden()
        e.trim()
        assertEquals("off", e.state().getString("phase"))
        assertFalse(leans[0].isAlive)
        e.shown()
        val s = e.idle()
        assertEquals(2, leans.size)
        assertEquals(listOf(false), checked(s))
        assertTrue(s.getBoolean("waiting"))
    }

    @Test
    fun stopWithoutACommandLeavesLeanStoppedUntilStarted() {
        val e = engine()
        e.shown(); e.idle()
        e.stop()
        assertEquals("stopped", e.state().getString("phase"))
        e.hidden(); e.shown()
        Thread.sleep(100)
        assertEquals(1, leans.size)
        e.start()
        e.idle()
        assertEquals(2, leans.size)
        assertNull(e.state().opt("returned").takeIf { it != JSONObject.NULL })
    }

    @Test
    fun stopDuringContinueKeepsEveryCommand() {
        kill(engine().apply { shown(); idle(); run("#eval 1"); idle(); run("#eval 2"); idle() })
        // a saved command that does not end
        val saved = JSONObject(sessionFile.readText())
        saved.getJSONArray("commands").getJSONObject(0).put("text", "loop")
        sessionFile.writeText(saved.toString())
        val e = engine()
        e.shown(); e.idle()
        e.continueSession()
        e.waitFor("continuing") { it.optString("busy") == "continue" && leans[0].texts.size == 2 }
        e.stop()
        val s = e.idle()
        assertEquals(listOf(listOf("1"), listOf("2")), answers(s))
        assertEquals(listOf(false, false), checked(s))
        assertTrue(s.isNull("returned"))
        assertTrue(s.getBoolean("waiting"))
        assertEquals(listOf(""), leans[1].texts)
    }

    @Test
    fun anInstallationThatEndsAfterStopStartsNoLean() {
        val pending = CompletableFuture<Unit>()
        installResult = { pending }
        missing = 1000
        sessionFile.writeText(ConsoleSession("import Mathlib.Tactic").toJson().toString())
        val e = engine()
        e.shown()
        e.waitFor("installing") { it.optString("phase") == "installing" }
        e.stop()
        pending.complete(Unit)
        Thread.sleep(200)
        assertTrue(leans.isEmpty())
        assertEquals("stopped", e.state().getString("phase"))
        e.start()
        e.idle()
        assertEquals(1, leans.size)
    }

    @Test
    fun everyStateIsNewerThanTheOnesBefore() {
        // a screen asks for the state when it attaches, while Lean's answer comes in: whichever
        // arrives last, the page keeps the newer one by its revision
        val e = engine()
        val pushed = CopyOnWriteArrayList<JSONObject>()
        e.setListener { pushed += it }
        e.shown(); e.idle()
        val asked = e.state()
        e.run("#eval 1"); e.idle()
        val revs = pushed.map { it.getLong("rev") }
        assertEquals(revs.sorted(), revs)
        assertEquals(revs.size, revs.toSet().size)
        assertTrue(revs.last() > asked.getLong("rev"))
        assertTrue(e.state().getLong("rev") > revs.last())
    }

    @Test
    fun aScreenAttachesToTheRunningConsole() {
        val e = engine()
        val first = CopyOnWriteArrayList<JSONObject>()
        val second = CopyOnWriteArrayList<JSONObject>()
        e.setListener { first += it }
        e.shown(); e.idle()
        e.run("loop")
        e.waitFor("running") { leans[0].texts.last() == "loop\n" }
        // the activity is recreated: the console goes on as it was
        e.hidden()
        e.setListener { second += it }
        e.shown()
        val s = e.state()
        assertEquals("run", s.getString("busy"))
        assertEquals(1, leans.size)
        val pushed = first.size
        e.stop()
        e.idle()
        assertEquals(pushed, first.size)
        assertTrue(second.any { it.optJSONObject("returned")?.optString("text") == "loop" })
    }

    @Test
    fun aStoppedCommandGoesToTheInputOnlyIfItIsEmpty() {
        val e = engine()
        e.shown(); e.idle()
        e.run("loop")
        e.waitFor("running") { leans[0].texts.last() == "loop\n" }
        e.setDraft("#check Nat")
        e.stop()
        val s = e.idle()
        assertEquals("#check Nat", s.getString("draft"))
        assertEquals("loop", s.getJSONObject("returned").getString("text"))
        assertEquals("#check Nat", JSONObject(sessionFile.readText()).getString("draft"))
    }

    @Test
    fun aFatalErrorEndsLeanSoThatNoEditChecksTheCommandsAgain() {
        val e = engine()
        e.shown(); e.idle()
        e.run("#eval 1"); e.idle()
        e.run("crash-worker")
        val s = e.waitFor("restarted") { leans.size == 2 && it.optString("phase") == "ready" && it.isNull("busy") }
        assertFalse(leans[0].isAlive)
        // the old Lean got no edit after the crash; the new one has the header only
        assertEquals("#eval 1\n\n${ConsoleSession.SEPARATOR}\n\ncrash-worker\n", leans[0].texts.last())
        assertEquals(listOf(""), leans[1].texts)
        assertEquals("crashed", s.getJSONObject("note").getString("kind"))
        assertEquals(listOf(false, false), checked(s))
        assertTrue(s.getBoolean("waiting"))
    }

    @Test
    fun aCommandRunsOnlyOnceItIsSaved() {
        val e = engine()
        e.shown(); e.idle()
        // the session cannot be written: its file's place is a folder
        sessionFile.delete()
        sessionFile.mkdirs()
        File(sessionFile, "x").writeText("")
        File(sessionFile.path + ".tmp").mkdirs()
        File(sessionFile.path + ".tmp", "x").writeText("")
        try { e.run("#eval 1"); fail("ran unsaved") } catch (x: ApiError) { assertEquals(507, x.status) }
        val s = e.state()
        assertEquals(0, s.getJSONArray("commands").length())
        assertFalse(s.isNull("saveError"))
        assertEquals(listOf(""), leans[0].texts)
    }

    /** A session as the page makes it (console/src/sessions.js) */
    private fun session(vararg commands: String, header: String = "", game: String? = null) = JSONObject()
        .put("id", "new").put("started", 1000).put("updated", 1000).put("game", game ?: JSONObject.NULL)
        .put("origin", JSONObject().put("kind", "course").put("title", "A lesson"))
        .put("header", header).put("headerAnswer", JSONObject.NULL).put("draft", "")
        .put("commands", JSONArray(commands.mapIndexed { i, c -> JSONObject().put("text", c).put("setup", i < commands.size - 1) }))

    @Test
    fun aLessonsCodeIsRunInstead() {
        val e = engine()
        e.shown(); e.idle()
        e.run("#eval 1"); e.idle()
        val before = e.saved()
        assertEquals("#eval 1", before.getJSONArray("commands").getJSONObject(0).getString("text"))
        e.open(session("def a := 2", "#eval 2"), run = true)
        var s = e.idle()
        // the running Lean goes on: it has the same imports
        assertEquals(1, leans.size)
        assertEquals("def a := 2\n\n${ConsoleSession.SEPARATOR}\n\n#eval 2\n", leans[0].texts.last())
        assertEquals(listOf(emptyList(), listOf("2")), answers(s))
        assertEquals("new", s.getString("id"))
        assertEquals("A lesson", s.getJSONObject("origin").getString("title"))
        assertEquals(listOf(true, false), s.getJSONArray("commands").let { cs -> (0 until cs.length()).map { cs.getJSONObject(it).getBoolean("setup") } })
        // what was entered stays for the arrows; the code of the lesson was not entered
        assertEquals("#eval 1", s.getJSONArray("history").let { it.getString(it.length() - 1) })
        val updated = s.getLong("updated")
        e.run("#eval 3")
        s = e.idle()
        assertTrue(s.getLong("updated") > updated)
        // the app ends: the session is there again with all that belongs to it
        kill(e)
        val again = engine().saved()
        assertEquals("new", again.getString("id"))
        assertEquals(1000L, again.getLong("started"))
        assertEquals(s.getLong("updated"), again.getLong("updated"))
        assertEquals("course", again.getJSONObject("origin").getString("kind"))
        assertTrue(again.getJSONArray("commands").getJSONObject(0).getBoolean("setup"))
        assertEquals(3, again.getJSONArray("commands").length())
    }

    @Test
    fun aLevelsCodeHasTheLibrariesOfItsGame() {
        val e = engine()
        e.shown(); e.idle()
        missing = 1000
        e.open(session("#eval 1", header = "import Game.Metadata", game = "owner/repo"), run = true)
        var s = e.idle()
        assertFalse(leans[0].isAlive)
        assertEquals(listOf(null, "owner/repo"), games)
        assertEquals(listOf<String?>("owner/repo"), installed)
        assertEquals("import Game.Metadata\n\n#eval 1\n", leans[1].texts.last())
        assertEquals("owner/repo", s.getString("game"))
        // another header keeps the game, unless the player wants the console's libraries
        e.setHeader("import Game.Levels")
        assertEquals("owner/repo", e.idle().getString("game"))
        e.setHeader("import Game.Levels", keepGame = false)
        s = e.idle()
        assertTrue(s.isNull("game"))
        assertEquals(listOf(null, "owner/repo", "owner/repo", null), games)
    }

    @Test
    fun anOldSessionWaitsForContinueAndLeanForThePage() {
        val e = engine()
        // the page has not said yet which session it goes on with
        e.shown(start = false)
        assertEquals(0, leans.size)
        e.open(session("#eval 1"), run = false)
        var s = e.idle()
        assertEquals(listOf(""), leans[0].texts)
        assertTrue(s.getBoolean("waiting"))
        e.continueSession()
        s = e.idle()
        assertEquals(listOf(listOf("1")), answers(s))
        e.clear()
        s = e.state()
        assertEquals(0, s.getJSONArray("commands").length())
        assertEquals(0, JSONObject(sessionFile.readText()).getJSONArray("commands").length())
        // a page that goes on with the session
        e.hidden()
        kill(e)
        val next = engine()
        next.shown(start = false)
        assertEquals(0, leans.size)
        next.ready()
        next.idle()
        assertEquals(1, leans.size)
    }

    @Test
    fun aSessionThatCannotBeSavedOrIsNotValidIsNotOpened() {
        val e = engine()
        e.shown(); e.idle()
        e.run("#eval 1"); e.idle()
        try { e.open(session("#eval 2", header = "#eval 3"), run = true); fail("a command in the header") } catch (x: ApiError) { assertEquals(400, x.status) }
        // the session's file cannot be written: a folder is in its place
        sessionFile.delete()
        File(sessionFile, "in the way").mkdirs()
        try { e.open(session("#eval 2"), run = true); fail("opened without saving") } catch (x: ApiError) { assertEquals(507, x.status) }
        val s = e.idle()
        assertEquals(listOf(listOf("1")), answers(s))
        assertEquals(1, leans.size)
    }

    @Test
    fun aLoopEndsWhenAnotherSessionIsOpened() {
        val e = engine()
        e.shown(); e.idle()
        e.run("loop")
        e.waitFor("running") { it.optString("busy") == "run" && leans[0].texts.last() == "loop\n" }
        e.open(session("#eval 2"), run = true)
        val s = e.idle()
        assertFalse(leans[0].isAlive)
        assertEquals(listOf(listOf("2")), answers(s))
        assertTrue(s.isNull("error"))
        assertTrue(s.isNull("returned"))
    }
}
