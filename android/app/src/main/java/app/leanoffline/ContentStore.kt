package app.leanoffline

import android.content.Context
import android.os.StatFs
import android.util.Log
import com.github.luben.zstd.ZstdInputStream
import org.json.JSONArray
import org.json.JSONObject
import java.io.BufferedInputStream
import java.io.File
import java.io.FileOutputStream
import java.io.IOException
import java.io.InputStream
import java.security.DigestInputStream
import java.security.MessageDigest
import java.util.concurrent.CompletableFuture
import java.util.concurrent.Executors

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
)

class NotEnoughStorage(val needed: Long, val available: Long) :
    IOException("Not enough storage: ${needed / 1_000_000} MB needed, ${available / 1_000_000} MB free")

/**
 * The Lean libraries and games ship as zstd-compressed tar bundles in the APK assets. Lean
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
 * [recover] runs before anything else uses the files: it removes the files of interrupted
 * installs (journals) and of bundles that are no longer in the index or changed.
 */
class ContentStore(private val context: Context) {
    val root = File(context.filesDir, "lib")
    private val records = File(root, ".bundles")
    private val staging = File(root, ".staging")

    class Bundle(
        val file: String, val sha256: String, val size: Long, val unpacked: Long, val files: Int,
        val eager: Boolean,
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
                b.getInt("files"), b.getBoolean("eager"),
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
            )
        }
    }

    /** Installs run one at a time, off the caller's thread. */
    private val installer = Executors.newSingleThreadExecutor { Thread(it, "content-install") }
    private val gameFutures = HashMap<String, CompletableFuture<Unit>>()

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
    fun recover() {
        File(context.filesDir, "content").takeIf { it.exists() }?.deleteRecursively() // v0.1/v0.2
        staging.deleteRecursively()
        records.mkdirs()
        // an interrupted install: its files may be partly in place, the record is missing
        records.listFiles { f -> f.name.endsWith(".journal") }?.forEach { j ->
            deleteListed(j)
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
                Log.i(TAG, "removing bundle $name")
                deleteListed(r)
                r.delete()
            }
        }
        pruneEmptyDirs(root)
    }

    private fun deleteListed(recordOrJournal: File) {
        val files = try { strings(JSONObject(recordOrJournal.readText()).getJSONArray("files")) } catch (_: Exception) { return }
        for (path in files) LeanServer.safeChild(root, path)?.delete()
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

    /** Installs [list]. [progress] receives (done, total) in compressed bytes. */
    private fun installAll(list: List<Bundle>, progress: (Long, Long) -> Unit) {
        if (list.isEmpty()) return
        root.mkdirs()
        val needed = list.sumOf { it.unpacked }
        val available = StatFs(root.path).availableBytes
        if (available < needed + MARGIN) throw NotEnoughStorage(needed + MARGIN, available)
        val total = list.sumOf { it.size }
        var done = 0L
        for (b in list) {
            val start = done
            install(b) { n -> progress(start + n, total) }
            done += b.size
            progress(done, total)
        }
    }

    @Synchronized
    private fun install(b: Bundle, progress: (Long) -> Unit) {
        if (isInstalled(b)) return
        val stage = File(staging, b.file)
        stage.deleteRecursively()
        stage.mkdirs()
        val digest = MessageDigest.getInstance("SHA-256")
        val files = mutableListOf<String>()
        context.assets.open("content/${b.file}").use { raw ->
            val counting = CountingInputStream(DigestInputStream(raw, digest), progress)
            val z = ZstdInputStream(BufferedInputStream(counting, 1 shl 20))
            try {
                untar(BufferedInputStream(z, 1 shl 20), stage) { files += it }
                // read the rest of the asset (after the end of the archive) so that the
                // digest covers all of it; bytes buffered above already went through it
                val buf = ByteArray(1 shl 16)
                while (counting.read(buf) >= 0) {}
            } finally {
                z.close()
            }
        }
        val sha = digest.digest().joinToString("") { "%02x".format(it) }
        if (sha != b.sha256) throw IOException("bundle ${b.file} is corrupt (SHA-256 mismatch)")
        if (files.size != b.files) throw IOException("bundle ${b.file}: ${files.size} files, expected ${b.files}")

        val list = JSONObject().put("sha256", b.sha256).put("files", JSONArray(files))
        writeAtomically(journalFile(b.file), list.toString())
        for (path in files) {
            val dest = LeanServer.safeChild(root, path) ?: throw IOException("bad path $path")
            dest.parentFile?.mkdirs()
            if (!File(stage, path).renameTo(dest)) throw IOException("could not move $path into place")
        }
        writeAtomically(recordFile(b.file), list.toString())
        journalFile(b.file).delete()
        stage.deleteRecursively()
        Log.i(TAG, "installed ${b.file} (${files.size} files)")
    }

    private fun writeAtomically(f: File, text: String) {
        val tmp = File(f.path + ".tmp")
        FileOutputStream(tmp).use { it.write(text.toByteArray(Charsets.UTF_8)); it.fd.sync() }
        if (!tmp.renameTo(f)) throw IOException("could not write $f")
    }

    /** First launch: the bundles every game needs and the games' data, on the caller's thread. */
    fun installEager(progress: (Long, Long) -> Unit) = installAll(eagerMissing(), progress)

    fun missingFor(game: GameEntry): List<Bundle> =
        game.bundles.mapNotNull { bundles[it] }.filter { !isInstalled(it) }

    /**
     * Installs what [game] still needs, in the background. Callers share one future per game;
     * a failed one is forgotten, so the next call tries again.
     */
    fun ensureGame(game: GameEntry): CompletableFuture<Unit> = synchronized(gameFutures) {
        gameFutures[game.id]?.takeIf { !it.isCompletedExceptionally }?.let { return it }
        val f = CompletableFuture<Unit>()
        gameFutures[game.id] = f
        installer.execute {
            try {
                val missing = missingFor(game)
                if (missing.isNotEmpty()) Log.i(TAG, "installing ${missing.size} bundles for ${game.id}")
                installAll(missing) { _, _ -> }
                f.complete(Unit)
            } catch (e: Throwable) {
                Log.w(TAG, "installing ${game.id} failed", e)
                synchronized(gameFutures) { if (gameFutures[game.id] === f) gameFutures.remove(game.id) }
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
        private const val MARGIN = 64L * 1024 * 1024

        private fun strings(a: JSONArray) = (0 until a.length()).map { a.getString(it) }

        /**
         * Minimal tar reader: regular files and directories, ustar/PAX/GNU long names.
         * [onFile] receives the path of every regular file, relative to [dest].
         */
        fun untar(input: InputStream, dest: File, onFile: (String) -> Unit = {}) {
            val header = ByteArray(512)
            val buf = ByteArray(1 shl 20)
            val destPath = dest.canonicalPath + File.separator
            var longName: String? = null
            while (true) {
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
                    '0', '\u0000', '7' -> {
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
