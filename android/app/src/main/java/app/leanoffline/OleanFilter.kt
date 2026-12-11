package app.leanoffline

import java.nio.ByteBuffer
import java.nio.ByteOrder

/**
 * Undoes the bundles' filter of Lean's .olean files (`"filter": "olean-ptr"`, see
 * content/olean_filter.py), which makes them compress smaller.
 *
 * An .olean file is a compacted region that Lean maps at the base address in its header (the
 * 8 bytes at 0x50, little-endian). Objects refer to each other by absolute address. The filter
 * replaced every 8-byte-aligned word w after the header with base <= w < base + size, at file
 * offset pos, by base + ((pos - (w - base)) mod size). For each pos that maps the range onto
 * itself and is its own inverse, so applying it again gives the original file.
 */
object OleanFilter {
    const val NAME = "olean-ptr"
    private const val HEADER = 0x58

    fun isOlean(name: String) = name.endsWith(".olean") || name.endsWith(".olean.server") || name.endsWith(".olean.private")

    /** Applies the filter to DATA in place (it is its own inverse). */
    fun apply(data: ByteArray) {
        val size = data.size
        if (size < HEADER || !(data[0] == 'o'.code.toByte() && data[1] == 'l'.code.toByte() &&
                data[2] == 'e'.code.toByte() && data[3] == 'a'.code.toByte() && data[4] == 'n'.code.toByte())) return
        val buf = ByteBuffer.wrap(data).order(ByteOrder.LITTLE_ENDIAN)
        val base = buf.getLong(0x50)
        val n = (size - HEADER) / 8
        // the same guard as the Python filter (a base this high is not an olean's)
        if (n == 0 || base < 0 || base > Long.MAX_VALUE - size) return
        val s = size.toLong()
        // the words in bulk, then a plain loop over them (no call per word)
        val view = ByteBuffer.wrap(data, HEADER, n * 8).slice().order(ByteOrder.LITTLE_ENDIAN).asLongBuffer()
        val words = LongArray(n)
        view.get(words)
        var pos = HEADER.toLong()
        for (i in 0 until n) {
            val o = words[i] - base
            if (o >= 0 && o < s) {
                // pos - o is in (-s, s): the remainder mod s without a division
                val d = pos - o
                words[i] = base + (if (d < 0) d + s else d)
            }
            pos += 8
        }
        view.rewind()
        view.put(words)
    }
}
