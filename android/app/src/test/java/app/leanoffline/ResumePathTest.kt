package app.leanoffline

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test
import java.io.File
import java.nio.file.Files

class ResumePathTest {
    @Test
    fun readingCourseResumesWithoutInstallingAGame() {
        assertEquals(ResumePath.READING, ResumePath.toSave("/reading/index.html"))
        assertEquals(ResumePath.READING, ResumePath.resolve(ResumePath.READING) { _, _ ->
            error("The reading course needs no game directory")
        })
        assertNull(ResumePath.toSave("/reading/../index.html"))
        assertNull(ResumePath.toSave("/reading/course.json"))
    }

    @Test
    fun theClientsRoutesAreKept() {
        for (p in listOf("/", "/g/hhu-adam/robo", "/g/hhu-adam/robo/babylon", "/g/hhu-adam/robo/babylon/5",
            "/g/hhu-adam/robo/babylon/conclusion", "/g/leanprover-community/nng4/tutorial/0")) {
            assertEquals(p, ResumePath.toSave(p))
        }
        assertEquals("/g/hhu-adam/robo/babylon", ResumePath.toSave("/g/hhu-adam/robo/babylon/"))
    }

    @Test
    fun otherPagesAndMalformedPathsAreNot() {
        for (p in listOf(null, "", "/preferences", "/impressum", "/g/robo", "/g/a/b/c/1/2", "/g/a/b/c/x",
            "/g/a/b/c/01", "/g/a/../c", "/g/a/./c", "/g/a/%2e%2e/c", "/g/a/b%2Fc", "/g/a\\b/c", "/g/a//b",
            "/g/a/b/c/-1", "/mathlib4_docs/index.html", "/api/data/a/b/game", "g/a/b",
            "/g/a/" + "b".repeat(400))) {
            assertNull(p, ResumePath.toSave(p))
        }
    }

    @Test
    fun savedPagesAreOpenedIfTheyStillExist() {
        val dir = Files.createTempDirectory("game").toFile()
        try {
            val data = File(dir, ".lake/gamedata").apply { mkdirs() }
            for (f in listOf("game.json", "level__Babylon__1.json", "level__Babylon__2.json", "level__Cantor__1.json")) {
                File(data, f).writeText("{}")
            }
            val find = { o: String, r: String -> if (o == "hhu-adam" && r.equals("robo", true)) dir else null }
            assertEquals("/", ResumePath.resolve(null, find))
            assertEquals("/", ResumePath.resolve("/", find))
            assertEquals("/", ResumePath.resolve("/preferences", find))
            assertEquals("/g/hhu-adam/robo", ResumePath.resolve("/g/hhu-adam/robo", find))
            assertEquals("/g/hhu-adam/robo/babylon/2", ResumePath.resolve("/g/hhu-adam/robo/babylon/2", find))
            assertEquals("/g/hhu-adam/robo/babylon", ResumePath.resolve("/g/hhu-adam/robo/babylon", find))
            assertEquals("/g/hhu-adam/robo/cantor/conclusion", ResumePath.resolve("/g/hhu-adam/robo/cantor/conclusion", find))
            assertEquals("/g/hhu-adam/robo/babylon/0", ResumePath.resolve("/g/hhu-adam/robo/babylon/0", find))
            // gone after an update: the world map
            assertEquals("/g/hhu-adam/robo", ResumePath.resolve("/g/hhu-adam/robo/babylon/3", find))
            assertEquals("/g/hhu-adam/robo", ResumePath.resolve("/g/hhu-adam/robo/samarkand", find))
            // a game no longer in the catalog
            assertEquals("/", ResumePath.resolve("/g/other/game/w/1", find))
            assertEquals("/", ResumePath.resolve("/g/hhu-adam/../robo", find))
            // not installed yet (no data): the world map, which installs it
            File(data, "level__Babylon__2.json").delete()
            data.deleteRecursively()
            assertEquals("/g/hhu-adam/robo", ResumePath.resolve("/g/hhu-adam/robo/babylon/2", find))
        } finally {
            dir.deleteRecursively()
        }
    }
}
