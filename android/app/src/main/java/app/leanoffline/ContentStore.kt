package app.leanoffline

import android.content.Context
import android.os.StatFs
import android.util.Log
import org.json.JSONArray
import org.json.JSONObject
import java.io.BufferedInputStream
import java.io.File
import java.io.FileOutputStream
import java.io.IOException
import java.io.InputStream
import java.io.InterruptedIOException
import java.security.DigestInputStream
import java.security.MessageDigest
import java.util.concurrent.Callable
import java.util.concurrent.CompletableFuture
import java.util.concurrent.ExecutionException
import java.util.concurrent.ExecutorService
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicBoolean
import org.tukaani.xz.BasicArrayCache
import org.tukaani.xz.XZInputStream

/** A game bundled with the app, from `assets/content/index.json`. */
data class GameEntry(
    /** `owner/repo`, lower case */
    val id: String,
    val owner: String,
    val repo: String,
    val title: String,
    /** the game's folder: level sources, `.lake/gamedata`, `.i18n` */
    val dir: File,
    /** `LEAN_PATH` entries, most specific first */
    val leanPath: List<File>,
    /** Lean options Lake would pass for the game's files */
    val options: JSONObject,
    /** the bundles the game needs, see [ContentStore] */
    val bundles: List<String>,
    /** its group in the list of games (content/games.json's catalog), if any */
    val group: String? = null,
    /** who made it, its license and translators (content/games.json's credits), if known */
    val credits: JSONObject? = null,
)

class NotEnoughStorage(val needed: Long, val available: Long) :
    IOException("Not enough storage: ${needed / 1_000_000} MB needed, ${available / 1_000_000} MB free")

/**
 * The Lean libraries and games ship as xz-compressed tar bundles in the APK assets. Lean
 * memory-maps its `.olean` files, so they are extracted into app-private storage, under
 * `files/lib/` with the layout of the build tree: one directory per package revision
 * (`lean/<version>/<pkg@rev>/`) and per game (`games/<owner>/<repo>/`).
 *
 * A package used by several games is split into bundles by the set of games that need each
 * file, all extracting into the package's one directory (Lean finds a package through the
 * first search-path root containing it, so a package cannot be spread over several roots).
 * Bundles needed by every game, and the games' own data, are installed on first launch;
 * the others when a game is first opened ([ensureGame]).
 *
 * Installing a bundle: extract into `.staging/<bundle>/`, verify the asset's SHA-256 and the
 * file count, write the journal `.bundles/<bundle>.journal` (the destination paths), move
 * every file into place, write the record `.bundles/<bundle>.json`, delete the journal.
 * Several bundles are extracted at a time ([extractors]); the steps from the journal on run
 * for one bundle at a time, in the order of the list.
 * [recover] runs before anything else uses the files, and again after a failed install: it
 * removes the staged files, the files of interrupted installs (journals) and of bundles that
 * are no longer in the index or changed.
 */
class ContentStore private constructor(private val context: Context) {
    val root = File(context.filesDir, "lib")
    private val records = File(root, ".bundles")
    private val staging = File(root, ".staging")

    class Bundle(
        val file: String, val sha256: String, val size: Long, val unpacked: Long, val files: Int,
        val eager: Boolean,
        /** how its .olean files were filtered ([OleanFilter.NAME]), or null */
        val filter: String?,
        /** its compression: [XZ] */
        val compression: String,
    )

    private val index: JSONObject by lazy {
        context.assets.open("content/index.json").use { JSONObject(it.readBytes().decodeToString()) }
    }

    val bundles: Map<String, Bundle> by lazy {
        val arr = index.getJSONArray("bundles")
        (0 until arr.length()).associate { i ->
            val b = arr.getJSONObject(i)
            b.getString("file") to Bundle(
                b.getString("file"), b.getString("sha256"), b.getLong("size"), b.getLong("unpacked"),
                b.getInt("files"), b.getBoolean("eager"), if (b.has("filter")) b.getString("filter") else null,
                b.optString("compression"),
            )
        }
    }

    val games: List<GameEntry> by lazy {
        val arr = index.getJSONArray("games")
        (0 until arr.length()).map { i ->
            val g = arr.getJSONObject(i)
            val lp = g.getJSONArray("leanPath")
            val owner = g.getString("owner")
            val repo = g.getString("repo")
            GameEntry(
                id = "$owner/$repo".lowercase(),
                owner = owner,
                repo = repo,
                title = g.optString("title", repo),
                dir = File(root, g.getString("dir")),
                leanPath = (0 until lp.length()).map { File(root, lp.getString(it)) },
                options = g.optJSONObject("options") ?: JSONObject(),
                bundles = strings(g.getJSONArray("bundles")),
                group = g.optString("group").ifEmpty { null },
                credits = g.optJSONObject("credits"),
            )
        }
    }

    /** The game `owner/repo`, null if the app does not have it */
    fun game(id: String): GameEntry? = games.firstOrNull { it.id == id.lowercase() }

    /** The Lean console's `LEAN_PATH` entries (core first) and its bundles, see make_bundles.py */
    val consoleLeanPath: List<File> by lazy {
        index.optJSONObject("console")?.optJSONArray("leanPath")?.let { a -> strings(a).map { File(root, it) } } ?: emptyList()
    }
    val consoleBundles: List<String> by lazy {
        index.optJSONObject("console")?.optJSONArray("bundles")?.let { strings(it) } ?: emptyList()
    }

    /**
     * Recovery and installs run one at a time on this thread, recovery first ([prepare]); one
     * store per process, so a recreated activity never touches files under a running install.
     */
    private val installer = Executors.newSingleThreadExecutor { Thread(it, "content-install") }
    private val installs = HashMap<String, CompletableFuture<Unit>>()
    private var prepared: CompletableFuture<Unit>? = null
    private var recovered = false
    /** test builds: the `failExtract` hook fails its bundle's first extraction in a process */
    private val failedExtract = AtomicBoolean(false)
    /** receives (done, total) compressed bytes of the first-launch install; set by the activity */
    @Volatile var progressListener: ((Long, Long) -> Unit)? = null
    /**
     * Whether recovery is deleting files (after an update changed bundles, many thousands of
     * them, seconds on a slow phone); [removingListener] hears when it starts
     */
    @Volatile var removing = false
        private set
    @Volatile var removingListener: (() -> Unit)? = null

    private fun startRemoving() {
        if (removing) return
        removing = true
        removingListener?.invoke()
    }

    /** Test builds only: pauses at named points, from `files/test-hooks.json` (root-written). */
    private val hooks: JSONObject? by lazy {
        if (!BuildConfig.WEBVIEW_DEBUG) null
        else File(context.filesDir, "test-hooks.json").takeIf { it.isFile }?.let {
            try { JSONObject(it.readText()) } catch (_: Exception) { null }
        }
    }

    /** Test builds only: the test hook NAME's text, e.g. `loseError` (see LeanServer) */
    fun testHook(name: String): String? = hooks?.optString(name, "")?.ifEmpty { null }

    private fun pause(point: String) {
        val ms = hooks?.optLong(point, 0) ?: 0
        if (ms > 0) {
            Log.i(TAG, "test hook: pause $point ${ms}ms")
            Thread.sleep(ms)
        }
    }

    private fun recordFile(b: String) = File(records, "$b.json")
    private fun journalFile(b: String) = File(records, "$b.journal")

    fun isInstalled(b: Bundle): Boolean {
        val r = recordFile(b.file)
        return r.isFile && try { JSONObject(r.readText()).getString("sha256") == b.sha256 } catch (_: Exception) { false }
    }

    fun eagerMissing(): List<Bundle> = bundles.values.filter { it.eager && !isInstalled(it) }

    /**
     * Brings the files in line with the index before anything uses them: finishes off
     * interrupted installs, removes bundles that are gone or changed, and the pre-0.3 layout.
     */
    @Synchronized
    private fun recover() {
        if (recovered) return
        try {
            recoverFiles()
        } finally {
            removing = false
        }
        recovered = true
    }

    private fun recoverFiles() {
        File(context.filesDir, "content").takeIf { it.exists() }?.let { // v0.1/v0.2
            startRemoving()
            it.deleteRecursively()
        }
        staging.deleteRecursively()
        records.mkdirs()
        // an interrupted install. With a record of the same contents it had finished (killed
        // before the journal was deleted): keep it. Otherwise invalidate any record first, then
        // remove the files, then the journal; each step can be redone after another interruption.
        records.listFiles { f -> f.name.endsWith(".journal") }?.forEach { j ->
            val name = j.name.removeSuffix(".journal")
            val record = recordFile(name)
            val done = sha(j) != null && sha(j) == sha(record)
            if (!done) {
                startRemoving()
                if (record.exists()) {
                    deleteListed(record)
                    record.delete()
                }
                deleteListed(j, rollback = true)
            }
            j.delete()
        }
        // unfinished record or journal writes (a journal is written before any file moves)
        records.listFiles { f -> f.name.endsWith(".tmp") }?.forEach { it.delete() }
        // bundles no longer in the index, or with other contents
        records.listFiles { f -> f.name.endsWith(".json") }?.forEach { r ->
            val name = r.name.removeSuffix(".json")
            val b = bundles[name]
            val sha = try { JSONObject(r.readText()).getString("sha256") } catch (_: Exception) { null }
            if (b == null || b.sha256 != sha) {
                startRemoving()
                Log.i(TAG, "removing bundle $name")
                pause("duringRemoval")
                deleteListed(r)
                r.delete()
            }
        }
        pruneEmptyDirs(root)
    }

    private fun sha(recordOrJournal: File): String? =
        try { JSONObject(recordOrJournal.readText()).getString("sha256") } catch (_: Exception) { null }

    private fun deleteListed(recordOrJournal: File, rollback: Boolean = false) {
        val files = try { strings(JSONObject(recordOrJournal.readText()).getJSONArray("files")) } catch (_: Exception) { return }
        for ((i, path) in files.withIndex()) {
            if (rollback && i == files.size / 2) pause("duringRollback")
            LeanServer.safeChild(root, path)?.delete()
        }
    }

    private fun pruneEmptyDirs(dir: File): Boolean {
        var empty = true
        dir.listFiles()?.forEach { f ->
            if (f.isDirectory) {
                if (f == records) { empty = false; return@forEach }
                if (pruneEmptyDirs(f)) f.delete() else empty = false
            } else empty = false
        }
        return empty
    }

    /**
     * Installs [list]. [progress] receives (done, total) in compressed bytes. The bundles are
     * extracted by [extractors] threads and promoted in the order of [list] as they are ready.
     */
    private fun installAll(list: List<Bundle>, progress: (Long, Long) -> Unit) {
        val todo = list.filter { !isInstalled(it) }
        if (todo.isEmpty()) return
        root.mkdirs()
        val needed = todo.sumOf { it.unpacked }
        val available = StatFs(root.path).availableBytes
        if (available < needed + MARGIN) throw NotEnoughStorage(needed + MARGIN, available)
        for (b in todo) {
            if (b.filter != null && b.filter != OleanFilter.NAME) throw IOException("bundle ${b.file}: unknown filter ${b.filter}")
            if (b.compression != XZ) throw IOException("bundle ${b.file}: unknown compression ${b.compression}")
        }
        val total = todo.sumOf { it.size }
        // the extractions report from their threads; one at a time, so that done only grows
        var done = 0L
        val add = { n: Long -> synchronized(todo) { done += n; progress(done, total) } }
        val threads = extractors(todo.size)
        Log.i(TAG, "installing ${todo.size} bundles, $threads at a time")
        val pool = Executors.newFixedThreadPool(threads) { Thread(it, "content-extract") }
        try {
            val extracted = todo.map { b ->
                pool.submit(Callable {
                    var last = 0L
                    extract(b) { n -> add(n - last); last = n }.also { add(b.size - last) }
                })
            }
            for (f in extracted) {
                val x = try { f.get() } catch (e: ExecutionException) { throw e.cause ?: e }
                promote(x)
            }
        } catch (e: Throwable) {
            // the other bundles may be staged, whole or in part, and a promotion may be half
            // done: once the extractions have stopped, recover as a new process would, so that
            // a retry in this process finds the space and starts clean
            stop(pool)
            Log.w(TAG, "install failed; recovering (staged: ${staging.list()?.size ?: 0})")
            try {
                recovered = false
                recover()
            } catch (r: Throwable) {
                e.addSuppressed(r)
            }
            throw e
        } finally {
            // no extraction may still write into the staging directory when this returns: the
            // next install of the same bundle starts by deleting it
            stop(pool)
        }
    }

    private fun stop(pool: ExecutorService) {
        pool.shutdownNow()
        while (!pool.awaitTermination(1, TimeUnit.MINUTES)) Log.w(TAG, "waiting for the extractions to stop")
    }

    private class Extracted(val b: Bundle, val stage: File, val files: List<String>)

    /** Extracts [b] into its staging directory and checks it; [progress] gets compressed bytes read. */
    private fun extract(b: Bundle, progress: (Long) -> Unit): Extracted {
        val stage = File(staging, b.file)
        stage.deleteRecursively()
        stage.mkdirs()
        val digest = MessageDigest.getInstance("SHA-256")
        val files = mutableListOf<String>()
        context.assets.open("content/${b.file}").use { raw ->
            val counting = CountingInputStream(DigestInputStream(raw, digest), progress)
            val z = XZInputStream(BufferedInputStream(counting, 1 shl 20), XZ_MEMORY_KIB, BasicArrayCache.getInstance())
            try {
                untar(BufferedInputStream(z, 1 shl 20), stage, unfilterOleans = b.filter == OleanFilter.NAME) { files += it }
                // decode the rest (the archive's padding), so that xz checks the stream's
                // integrity, and read the rest of the asset, so that the digest covers all of it
                val buf = ByteArray(1 shl 16)
                while (z.read(buf) >= 0) {}
                while (counting.read(buf) >= 0) {}
            } finally {
                z.close()
            }
        }
        if (testHook("failExtract") == b.file && failedExtract.compareAndSet(false, true))
            throw IOException("test hook: failExtract ${b.file}")
        val sha = digest.digest().joinToString("") { "%02x".format(it) }
        if (sha != b.sha256) throw IOException("bundle ${b.file} is corrupt (SHA-256 mismatch)")
        if (files.size != b.files) throw IOException("bundle ${b.file}: ${files.size} files, expected ${b.files}")
        return Extracted(b, stage, files)
    }

    /** Moves an extracted bundle into place: journal, files, record (see the class comment). */
    @Synchronized
    private fun promote(x: Extracted) {
        val b = x.b
        val list = JSONObject().put("sha256", b.sha256).put("files", JSONArray(x.files))
        writeAtomically(journalFile(b.file), list.toString())
        pause("beforePromote")
        for (path in x.files) {
            val dest = LeanServer.safeChild(root, path) ?: throw IOException("bad path $path")
            dest.parentFile?.mkdirs()
            if (!File(x.stage, path).renameTo(dest)) throw IOException("could not move $path into place")
        }
        writeAtomically(recordFile(b.file), list.toString())
        pause("afterRecord")
        journalFile(b.file).delete()
        x.stage.deleteRecursively()
        Log.i(TAG, "installed ${b.file} (${x.files.size} files)")
    }

    /**
     * How many bundles to extract at a time: one per processor, as far as half the heap allows
     * (each extraction holds an xz dictionary of at most 32 MiB and an .olean file of a few MB).
     */
    private fun extractors(bundles: Int): Int {
        val rt = Runtime.getRuntime()
        val byMemory = (rt.maxMemory() / 2 / PER_EXTRACTION).toInt()
        return minOf(bundles, rt.availableProcessors(), byMemory).coerceAtLeast(1)
    }

    private fun writeAtomically(f: File, text: String) {
        val tmp = File(f.path + ".tmp")
        FileOutputStream(tmp).use { it.write(text.toByteArray(Charsets.UTF_8)); it.fd.sync() }
        if (!tmp.renameTo(f)) throw IOException("could not write $f")
    }

    /**
     * Recovery (once per process), then the bundles every game needs and the games' data.
     * Every activity gets the same future; a failed one is forgotten, so calling again retries.
     */
    fun prepare(): CompletableFuture<Unit> = synchronized(installs) {
        prepared?.takeIf { !it.isCompletedExceptionally }?.let { return it }
        val f = CompletableFuture<Unit>()
        prepared = f
        installer.execute {
            try {
                recover()
                installAll(eagerMissing()) { done, total -> progressListener?.invoke(done, total) }
                f.complete(Unit)
            } catch (e: Throwable) {
                Log.w(TAG, "preparing the content failed", e)
                synchronized(installs) { if (prepared === f) prepared = null }
                f.completeExceptionally(e)
            }
        }
        f
    }

    fun missingFor(game: GameEntry): List<Bundle> = missing(game.bundles)

    fun missing(names: List<String>): List<Bundle> = names.mapNotNull { bundles[it] }.filter { !isInstalled(it) }

    /**
     * Installs what [game] still needs, in the background. Callers share one future per game;
     * a failed one is forgotten, so the next call tries again.
     */
    fun ensureGame(game: GameEntry): CompletableFuture<Unit> = ensureBundles(game.id, game.bundles)

    /**
     * Installs the bundles of [names] that are missing, in the background; [progress] gets
     * (done, total) compressed bytes. Callers with the same [key] share one future (and the first
     * caller's [progress]); a failed one is forgotten, so the next call tries again.
     */
    fun ensureBundles(key: String, names: List<String>, progress: (Long, Long) -> Unit = { _, _ -> }): CompletableFuture<Unit> =
        synchronized(installs) {
            installs[key]?.takeIf { !it.isCompletedExceptionally }?.let { return it }
            val f = CompletableFuture<Unit>()
            installs[key] = f
            installer.execute {
                try {
                    recover() // a no-op after prepare(), which the activities always run first
                    val missing = missing(names)
                    if (missing.isNotEmpty()) Log.i(TAG, "installing ${missing.size} bundles for $key")
                    installAll(missing, progress)
                    f.complete(Unit)
                } catch (e: Throwable) {
                    Log.w(TAG, "installing $key failed", e)
                    synchronized(installs) { if (installs[key] === f) installs.remove(key) }
                    f.completeExceptionally(e)
                }
            }
            f
        }

    private class CountingInputStream(private val inner: InputStream, private val report: (Long) -> Unit) :
        InputStream() {
        private var count = 0L
        private var lastReport = 0L
        private fun add(n: Int) {
            if (n > 0) {
                count += n
                if (count - lastReport > (4 shl 20)) {
                    lastReport = count
                    report(count)
                }
            }
        }
        override fun read(): Int = inner.read().also { if (it >= 0) add(1) }
        override fun read(b: ByteArray, off: Int, len: Int): Int = inner.read(b, off, len).also { add(it) }
        override fun close() = inner.close()
    }

    companion object {
        private const val TAG = "LeanContent"

        @Volatile private var instance: ContentStore? = null

        /** The process-wide store. */
        fun get(context: Context): ContentStore = instance ?: synchronized(this) {
            instance ?: ContentStore(context.applicationContext).also { instance = it }
        }
        private const val MARGIN = 64L * 1024 * 1024
        /** the bundles' compression (make_bundles.py) */
        const val XZ = "xz"
        /** the most memory an xz decoder may use: make_bundles.py's dictionaries are at most 32 MiB */
        private const val XZ_MEMORY_KIB = 40 * 1024
        /**
         * the heap an extraction may use: the decoder, two 1 MiB buffers, an .olean in memory, and
         * garbage (five at a time peaked at about 300 MB of heap on the test device)
         */
        private const val PER_EXTRACTION = 64L shl 20

        private fun strings(a: JSONArray) = (0 until a.length()).map { a.getString(it) }

        /**
         * Minimal tar reader: regular files and directories, ustar/PAX/GNU long names.
         * [onFile] receives the path of every regular file, relative to [dest]. With
         * [unfilterOleans], .olean files are unfiltered ([OleanFilter]) as they are written.
         */
        fun untar(input: InputStream, dest: File, unfilterOleans: Boolean = false, onFile: (String) -> Unit = {}) {
            val header = ByteArray(512)
            val buf = ByteArray(1 shl 20)
            val destPath = dest.canonicalPath + File.separator
            var longName: String? = null
            while (true) {
                if (Thread.interrupted()) throw InterruptedIOException("extraction interrupted")
                if (!readFully(input, header)) break
                if (header.all { it == 0.toByte() }) break
                val type = header[156].toInt().toChar()
                val size = parseOctal(header, 124, 12)
                var name = longName ?: run {
                    val n = cString(header, 0, 100)
                    val prefix = if (String(header, 257, 5, Charsets.US_ASCII) == "ustar") cString(header, 345, 155) else ""
                    if (prefix.isNotEmpty()) "$prefix/$n" else n
                }
                longName = null
                when (type) {
                    'x' -> { // PAX extended header: records "len key=value\n"
                        val data = readData(input, size)
                        longName = parsePaxPath(data)
                        continue
                    }
                    'L' -> { // GNU long name
                        longName = String(readData(input, size), Charsets.UTF_8).trimEnd('\u0000')
                        continue
                    }
                    'g' -> { readData(input, size); continue }
                }
                name = name.trimStart('/')
                val out = File(dest, name)
                if (!out.canonicalPath.startsWith(destPath)) throw IOException("bad tar entry $name")
                when (type) {
                    '0', '\u0000', '7' -> if (unfilterOleans && OleanFilter.isOlean(name)) {
                        val data = readData(input, size)
                        OleanFilter.apply(data)
                        out.parentFile?.mkdirs()
                        FileOutputStream(out).use { it.write(data) }
                        onFile(name)
                    } else {
                        out.parentFile?.mkdirs()
                        FileOutputStream(out).use { fos ->
                            var left = size
                            while (left > 0) {
                                val n = input.read(buf, 0, minOf(buf.size.toLong(), left).toInt())
                                if (n < 0) throw IOException("truncated tar")
                                fos.write(buf, 0, n)
                                left -= n
                            }
                        }
                        skipPadding(input, size)
                        onFile(name)
                    }
                    '5' -> out.mkdirs()
                    else -> { readData(input, size) } // links etc. are not used
                }
            }
        }

        private fun readFully(input: InputStream, b: ByteArray): Boolean {
            var off = 0
            while (off < b.size) {
                val n = input.read(b, off, b.size - off)
                if (n < 0) {
                    if (off == 0) return false
                    throw IOException("truncated tar header")
                }
                off += n
            }
            return true
        }

        private fun readData(input: InputStream, size: Long): ByteArray {
            val data = ByteArray(size.toInt())
            if (size > 0 && !readFully(input, data)) throw IOException("truncated tar")
            skipPadding(input, size)
            return data
        }

        private fun skipPadding(input: InputStream, size: Long) {
            val pad = ((512 - size % 512) % 512).toInt()
            if (pad > 0) readFully(input, ByteArray(pad))
        }

        private fun parseOctal(b: ByteArray, off: Int, len: Int): Long {
            var r = 0L
            for (i in off until off + len) {
                val c = b[i].toInt()
                if (c == 0 || c == ' '.code) { if (r > 0) break else continue }
                r = r * 8 + (c - '0'.code)
            }
            return r
        }

        private fun cString(b: ByteArray, off: Int, len: Int): String {
            var end = off
            while (end < off + len && b[end] != 0.toByte()) end++
            return String(b, off, end - off, Charsets.UTF_8)
        }

        private fun parsePaxPath(data: ByteArray): String? {
            var i = 0
            var path: String? = null
            while (i < data.size) {
                var sp = i
                while (sp < data.size && data[sp] != ' '.code.toByte()) sp++
                if (sp >= data.size) break
                val len = String(data, i, sp - i, Charsets.US_ASCII).toIntOrNull() ?: break
                val rec = String(data, sp + 1, len - (sp + 1 - i) - 1, Charsets.UTF_8)
                val eq = rec.indexOf('=')
                if (eq > 0 && rec.substring(0, eq) == "path") path = rec.substring(eq + 1)
                i += len
            }
            return path
        }
    }
}
