package app.leanoffline

import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class OleanFilterTest {
    private fun hex(s: String) = ByteArray(s.length / 2) { s.substring(2 * it, 2 * it + 2).toInt(16).toByte() }

    // A made-up .olean of 171 bytes (base 0x4235fe550000): words at, inside and outside the range
    // [base, base + size), the largest word, and 3 bytes after the last whole word; FILTERED is
    // what content/olean_filter.py makes of it.
    private val original = hex(
        "6f6c65616e0201342e33362e3000000000000000000000000000000000000000000000000000000000000000" +
            "000000000000000000000000000000000000000000000000000000000000000000000000000055fe35420000" +
            "00000000000000000100000000000000000055fe35420000580055fe35420000600055fe35420000000155fe" +
            "35420000ffffffffffffffffffff54fe354200007f0055fe354200003930000000000000010203",
    )
    private val filtered = hex(
        "6f6c65616e0201342e33362e3000000000000000000000000000000000000000000000000000000000000000" +
            "000000000000000000000000000000000000000000000000000000000000000000000000000055fe35420000" +
            "00000000000000000100000000000000680055fe35420000180055fe35420000180055fe35420000000155fe" +
            "35420000ffffffffffffffffffff54fe35420000190055fe354200003930000000000000010203",
    )

    @Test
    fun undoesThePythonFilter() {
        assertTrue(original.size == 171 && filtered.size == 171)
        val d = filtered.copyOf()
        OleanFilter.apply(d)
        assertArrayEquals(original, d)
    }

    @Test
    fun isItsOwnInverse() {
        val d = original.copyOf()
        OleanFilter.apply(d)
        assertArrayEquals(filtered, d)
        OleanFilter.apply(d)
        assertArrayEquals(original, d)
    }

    @Test
    fun leavesOtherFilesAlone() {
        val d = "not an olean file, but long enough to have a header and words after it".repeat(3).toByteArray()
        val copy = d.copyOf()
        OleanFilter.apply(d)
        assertArrayEquals(copy, d)
        assertTrue(OleanFilter.isOlean("lean/x/Mathlib/Order/Basic.olean.private"))
        assertFalse(OleanFilter.isOlean("lean/x/Mathlib/Order/Basic.ir"))
    }
}
