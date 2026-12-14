package app.leanoffline

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.tukaani.xz.XZInputStream
import java.io.ByteArrayInputStream
import java.io.File
import java.nio.file.Files

/** A bundle as make_bundles.py compresses it (xz, LZMA2 with lc=0, lp=3, pb=3), read as the app reads one. */
class BundleXzTest {
    private fun hex(s: String) = ByteArray(s.length / 2) { s.substring(2 * it, 2 * it + 2).toInt(16).toByte() }

    // a tar of two files, compressed by Python's lzma with make_bundles.py's settings (1 MiB dictionary)
    private val bundle = hex(
        "fd377a585a0000016922de360200210110000000a8708e86e027ff00a8a20036194826e179c0d6671847384dccc08f7e" +
            "71bcc35ed9dbd060ec6b323ac552eb74dc84d10193fe06a6f42bd3c3aab4f117c1e7df97b2b46204594f7d8c7ae91fa8" +
            "ca962bbdc7a9cf9b5d953251aef0e313e2b9719895bd3df81249a56e25a3db067fba3412bdbe76d2e4448455bd139586" +
            "2a93eb24cfbad57269a5fad807e9510774956b456b115e949c9d68c3a4f4c00c7f3389d7fd9d2059d00ecfcccfecf15e" +
            "b51eeb5d5b1f000082db85740001c00180500000527b386e3e300d8b020000000001595a",
    )

    @Test
    fun extractsAnXzBundle() {
        val dest = Files.createTempDirectory("bundle").toFile()
        try {
            val files = mutableListOf<String>()
            XZInputStream(ByteArrayInputStream(bundle), 40 * 1024).use { z ->
                ContentStore.untar(z, dest) { files += it }
                // the rest of the stream: the archive's padding, then xz's checks
                assertTrue(z.readAllBytes().all { it == 0.toByte() })
            }
            assertEquals(listOf("lean/pkg/A/B.olean.server", "games/o/r/x.json"), files)
            assertEquals("lean offline ".repeat(9), File(dest, "lean/pkg/A/B.olean.server").readText())
            assertEquals("{\"k\": 1}\n", File(dest, "games/o/r/x.json").readText())
        } finally {
            dest.deleteRecursively()
        }
    }
}
