package app.leanoffline

import android.content.Context
import android.os.StatFs
import android.util.Log
import com.github.luben.zstd.ZstdInputStream
import org.json.JSONObject
import java.io.BufferedInputStream
import java.io.File
import java.io.FileOutputStream
import java.io.IOException
import java.io.InputStream

/** A game bundled with the app, from `assets/content/index.json`. */
data class GameEntry(
    val owner: String,
    val repo: String,
    val title: String,
    /** the game's folder: level sources, `.lake/gamedata`, `.i18n` */
    val dir: File,
    /** `LEAN_PATH` entries, most specific first */
    val leanPath: List<File>,
    /** Lean options Lake would pass for the game's files */
    val options: JSONObject,
)

class NotEnoughStorage(val needed: Long, val available: Long) : IOException("not enough storage")

/**
 * The Lean libraries and games ship as zstd-compressed tar bundles in the APK assets.
 * They are extracted once per content version into app-private persistent storage
 * (Lean memory-maps its `.olean` files, so they must be real files).
 */
class ContentStore(private val context: Context) {
    private val root = File(context.filesDir, "content")

    private val index: JSONObject by lazy {
        context.assets.open("content/index.json").use { JSONObject(it.readBytes().decodeToString()) }
    }

    val version: String get() = index.getString("version")
    private val installDir: File get() = File(root, version)
    private val marker: File get() = File(installDir, ".installed")

    fun isInstalled(): Boolean = marker.exists()

    /** Bytes the bundles take once extracted. */
    fun unpackedSize(): Long {
        val bundles = index.getJSONArray("bundles")
        return (0 until bundles.length()).sumOf { bundles.getJSONObject(it).getLong("unpacked") }
    }

    /**
     * Extracts all bundles. [progress] receives (done, total) in compressed bytes.
     * Safe to call again after an interruption: an unfinished install is redone.
     */
    @Synchronized
    fun install(progress: (Long, Long) -> Unit) {
        if (isInstalled()) return
        root.mkdirs()
        // remove other versions and any partial install first
        root.listFiles()?.forEach { it.deleteRecursively() }
        val needed = unpackedSize()
        val available = StatFs(root.path).availableBytes
        if (available < needed + 64L * 1024 * 1024) throw NotEnoughStorage(needed, available)

        val tmp = File(root, "$version.partial")
        tmp.mkdirs()
        val bundles = index.getJSONArray("bundles")
        val total = (0 until bundles.length()).sumOf { bundles.getJSONObject(it).getLong("size") }
        var done = 0L
        for (i in 0 until bundles.length()) {
            val b = bundles.getJSONObject(i)
            val name = b.getString("file")
            val start = done
            context.assets.open("content/$name").use { raw ->
                val counting = CountingInputStream(raw) { n -> progress(start + n, total) }
                ZstdInputStream(BufferedInputStream(counting, 1 shl 20)).use { z ->
                    untar(BufferedInputStream(z, 1 shl 20), tmp)
                }
            }
            done += b.getLong("size")
            progress(done, total)
            Log.i(TAG, "extracted $name")
        }
        if (!tmp.renameTo(installDir)) throw IOException("could not finalize $tmp")
        marker.writeText(version)
    }

    fun games(): List<GameEntry> {
        val games = index.getJSONArray("games")
        return (0 until games.length()).map { i ->
            val g = games.getJSONObject(i)
            val lp = g.getJSONArray("leanPath")
            GameEntry(
                owner = g.getString("owner"),
                repo = g.getString("repo"),
                title = g.optString("title", g.getString("repo")),
                dir = File(installDir, g.getString("dir")),
                leanPath = (0 until lp.length()).map { File(installDir, lp.getString(it)) },
                options = g.optJSONObject("options") ?: JSONObject(),
            )
        }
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

        /** Minimal tar reader: regular files and directories, ustar/PAX/GNU long names. */
        fun untar(input: InputStream, dest: File) {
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
