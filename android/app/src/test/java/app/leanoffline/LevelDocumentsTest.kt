package app.leanoffline

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertNull
import org.junit.Test
import java.io.File
import java.nio.file.Files

class LevelDocumentsTest {
    @Test
    fun theHeaderEndsAtTheFirstCommand() {
        val src = "import Game.Metadata\n\nWorld \"Babylon\"\nLevel 5\n"
        assertEquals("import Game.Metadata\n\n", LevelHeaders.header(src))
    }

    @Test
    fun commentsAndIndentationBeforeTheFirstCommandBelongToTheHeader() {
        val src = "-- a level\nimport Game.Metadata -- the game\nimport Game.Levels.Cantor.L01\n\n-- next\n  World \"Cantor\"\n"
        assertEquals("-- a level\nimport Game.Metadata -- the game\nimport Game.Levels.Cantor.L01\n\n-- next\n  ",
            LevelHeaders.header(src))
    }

    @Test
    fun theImportsAreTheModulesOfTheImportLines() {
        assertEquals(listOf("Game.Metadata", "Game.Levels.Cantor.L01"),
            LevelHeaders.imports("-- x\nimport Game.Metadata -- the game\nimport Game.Levels.Cantor.L01--y\n\nWorld \"C\"\n"))
        assertNull(LevelHeaders.imports("prelude\nimport A\nWorld \"W\"\n"))
    }

    @Test
    fun windowsLineEndingsAreKept() {
        assertEquals("import A\r\n\r\n", LevelHeaders.header("import A\r\n\r\nWorld \"W\"\r\n"))
    }

    @Test
    fun otherHeaderSyntaxIsNotShared() {
        for (src in listOf(
            "/- block -/\nimport A\nWorld \"W\"\n",
            "import A\n/-- doc -/\ntheorem t : True := trivial\n",
            "prelude\nimport A\nWorld \"W\"\n",
            "module\nimport A\nWorld \"W\"\n",
            "public import A\nWorld \"W\"\n",
            "import A import B\nWorld \"W\"\n",
            "import A\n", // no command
        )) assertNull(src, LevelHeaders.header(src))
    }

    @Test
    fun levelsWithTheSameImportsShareTheDocumentOfTheSmallestModule() {
        val game = Files.createTempDirectory("game").toFile()
        try {
            val l1 = write(game, "Game/Levels/W/L01.lean", "import Game.Metadata\n\nWorld \"W\"\nLevel 1\n")
            // other blank lines and comments: the same imports
            val l2 = write(game, "Game/Levels/W/L02.lean", "-- two\nimport Game.Metadata\n\n\nWorld \"W\"\nLevel 2\n")
            val l3 = write(game, "Game/Levels/W/L03.lean", "import Game.Metadata\nimport Game.Levels.W.L02\n\nWorld \"W\"\nLevel 3\n")
            val odd = write(game, "Game/Levels/W/L04.lean", "/- x -/\nimport Game.Metadata\n\nWorld \"W\"\nLevel 4\n")
            write(game, "Game/Metadata.lean", "import GameServer\n\nopen Lean\n")
            write(game, "Game.lean", "import Game.Levels.W.L01\n\nDependency W → V\n")
            val docs = GameDocuments(game)
            val (k1, f1) = docs.documentFor(l1.readText(), l1)
            val (k2, f2) = docs.documentFor(l2.readText(), l2)
            assertEquals(k1, k2)
            assertEquals(l1, f1)
            assertEquals(l1, f2)
            val (k3, f3) = docs.documentFor(l3.readText(), l3)
            assertNotEquals(k1, k3)
            assertEquals(l3, f3)
            val (k4, f4) = docs.documentFor(odd.readText(), odd)
            assertEquals("module:${odd.path}", k4)
            assertEquals("imports:Game.Metadata", k1)
            assertEquals(odd, f4)
            assertEquals("Game.Levels.W.L01", LevelHeaders.moduleOf(game, l1))
        } finally {
            game.deleteRecursively()
        }
    }

    private fun write(dir: File, path: String, text: String): File =
        File(dir, path).apply { parentFile!!.mkdirs(); writeText(text) }
}
