package app.leanoffline

import org.json.JSONArray
import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class ConsoleSessionTest {
    private fun diag(line: Int, character: Int, message: String, severity: Int = 1, endLine: Int = line, endCharacter: Int = character + 1) =
        JSONObject()
            .put("range", JSONObject()
                .put("start", JSONObject().put("line", line).put("character", character))
                .put("end", JSONObject().put("line", endLine).put("character", endCharacter)))
            .put("severity", severity)
            .put("message", message)

    private fun session(header: String, vararg commands: String) =
        ConsoleSession(header, commands.map { ConsoleCommand(it) }.toMutableList())

    @Test
    fun theDocumentIsTheHeaderAndTheCommandsSeparatedByBlankLines() {
        val s = session("import Mathlib.Tactic", "def double (n : Nat) := n + n", "#eval double 21",
            "example : double 3 = 6 := by\n  rfl")
        assertEquals(
            "import Mathlib.Tactic\n\ndef double (n : Nat) := n + n\n\n#eval double 21\n\nexample : double 3 = 6 := by\n  rfl\n",
            s.document(),
        )
        assertEquals(listOf(2, 4, 6), s.startLines())
        assertEquals("import Mathlib.Tactic\n\ndef double (n : Nat) := n + n\n", s.document(1))
        assertEquals("import Mathlib.Tactic\n", s.document(0))
        val noHeader = session("", "#eval 1", "#check Nat")
        assertEquals("#eval 1\n\n#check Nat\n", noHeader.document())
        assertEquals(listOf(0, 2), noHeader.startLines())
        assertEquals("", session("").document())
    }

    @Test
    fun textIsNormalized() {
        assertEquals("a\n  b", ConsoleSession.normalize("\n \r\na\r\n  b  \n\n"))
        assertEquals("", ConsoleSession.normalize(" \n\t\n"))
        val s = ConsoleSession("import Mathlib.Tactic\r\n\r\n")
        assertEquals("import Mathlib.Tactic", s.header)
    }

    @Test
    fun messagesGoToTheirCommandsByLine() {
        val s = session("import Mathlib.Tactic", "def double (n : Nat) := n + n", "#eval double 21",
            "example : double 3 = 7 := by\n  rfl", "#check double")
        s.assign(JSONArray()
            .put(diag(4, 0, "42", severity = 3))
            .put(diag(7, 2, "The rfl tactic failed", endLine = 7, endCharacter = 5))
            .put(diag(6, 26, "unsolved goals"))
            .put(diag(9, 0, "double (n : Nat) : Nat", severity = 3)))
        assertEquals(emptyList<ConsoleMessage>(), s.headerAnswer)
        assertEquals(emptyList<ConsoleMessage>(), s.commands[0].answer)
        assertEquals(listOf(ConsoleMessage(3, 0, 0, 0, 1, "42")), s.commands[1].answer)
        // relative lines, in the order of their positions
        assertEquals(listOf("unsolved goals", "The rfl tactic failed"), s.commands[2].answer!!.map { it.text })
        assertEquals(ConsoleMessage(1, 1, 2, 1, 5, "The rfl tactic failed"), s.commands[2].answer!![1])
        assertEquals(listOf("double (n : Nat) : Nat"), s.commands[3].answer!!.map { it.text })
        assertTrue(s.commands.all { it.checked })
    }

    @Test
    fun anUnfinishedCommandKeepsItsErrorAndTheBlankLineAfterACommandIsItsOwn() {
        // Lean reports `def f (n : Nat) :=` followed by `#eval 2` at the end of `:=`
        val s = session("", "def f (n : Nat) :=", "#eval 2")
        s.assign(JSONArray().put(diag(0, 18, "unexpected token '#eval'; expected term")).put(diag(1, 0, "x")).put(diag(2, 0, "2", 3)))
        assertEquals(listOf("unexpected token '#eval'; expected term", "x"), s.commands[0].answer!!.map { it.text })
        assertEquals(listOf("2"), s.commands[1].answer!!.map { it.text })
    }

    @Test
    fun importErrorsGoToTheHeaderAndMessagesPastTheEndToTheLastCommand() {
        val s = session("import Mathlib.Nope\nimport Mathlib.Tactic", "#eval 1", "theorem t : True := by")
        s.assign(JSONArray()
            .put(diag(0, 0, "unknown module prefix 'Mathlib.Nope'"))
            .put(diag(2, 0, "blank line after the header"))
            .put(diag(7, 0, "unexpected end of input")))
        assertEquals(listOf("unknown module prefix 'Mathlib.Nope'", "blank line after the header"), s.headerAnswer!!.map { it.text })
        assertEquals(emptyList<ConsoleMessage>(), s.commands[0].answer)
        assertEquals(listOf("unexpected end of input"), s.commands[1].answer!!.map { it.text })
        assertEquals(2, s.commands[1].answer!![0].line)
    }

    @Test
    fun aDocumentWithFewerCommandsAnswersOnlyThose() {
        val s = session("", "#eval 1", "#eval 2")
        s.commands[1].answer = listOf(ConsoleMessage(3, 0, 0, 0, 5, "2"))
        s.assign(JSONArray().put(diag(0, 0, "1", 3)), n = 1)
        assertEquals(listOf("1"), s.commands[0].answer!!.map { it.text })
        assertTrue(s.commands[0].checked)
        // the second is not in the document: its saved answer stays, unchecked
        assertEquals(listOf("2"), s.commands[1].answer!!.map { it.text })
        assertFalse(s.commands[1].checked)
    }

    @Test
    fun aNewVersionReplacesEveryAnswer() {
        val s = session("", "def a := 1", "#eval a")
        s.assign(JSONArray().put(diag(2, 0, "1", 3)))
        assertEquals(1, s.commands[1].answer!!.size)
        s.assign(JSONArray().put(diag(0, 4, "error in a")))
        assertEquals(listOf("error in a"), s.commands[0].answer!!.map { it.text })
        assertEquals(emptyList<ConsoleMessage>(), s.commands[1].answer)
    }

    @Test
    fun savedSessionsOpenWithTheirAnswersUnchecked() {
        val s = session("import Mathlib.Tactic", "def double (n : Nat) := n + n", "#eval double 21")
        s.assign(JSONArray().put(diag(4, 0, "42", 3)).put(diag(0, 0, "a header warning", 2)))
        s.remember("#eval double 21")
        val loaded = ConsoleSession.fromJson(JSONObject(s.toJson().toString()))
        assertEquals(s.document(), loaded.document())
        assertEquals(s.commands.map { it.answer }, loaded.commands.map { it.answer })
        assertEquals(s.headerAnswer, loaded.headerAnswer)
        assertEquals(listOf("#eval double 21"), loaded.history)
        assertTrue(loaded.commands.none { it.checked })
    }

    @Test
    fun aCommandWithoutAnAnswerIsSavedSo() {
        val s = session("", "#eval 1")
        val loaded = ConsoleSession.fromJson(JSONObject(s.toJson().toString()))
        assertNull(loaded.commands[0].answer)
        assertNull(loaded.headerAnswer)
        // unknown or missing fields: an empty session
        val empty = ConsoleSession.fromJson(JSONObject().put("format", 1))
        assertEquals("", empty.document())
        assertTrue(empty.history.isEmpty())
    }

    @Test
    fun theHistoryKeepsTheLastEntriesWithoutRepeats() {
        val s = ConsoleSession()
        s.remember("#eval 1")
        s.remember("#eval 1\n")
        s.remember("   ")
        assertEquals(listOf("#eval 1"), s.history)
        for (i in 0 until 150) s.remember("#eval $i")
        assertEquals(ConsoleSession.HISTORY, s.history.size)
        assertEquals("#eval 149", s.history.last())
        assertEquals("#eval 50", s.history.first())
    }

    @Test
    fun commandsThatLeanWouldReadAsTheHeader() {
        assertEquals("import", ConsoleSession.headerKeyword("import Mathlib"))
        assertEquals("import", ConsoleSession.headerKeyword("  -- a comment\n/- and\n another -/\nimport Mathlib"))
        assertEquals("prelude", ConsoleSession.headerKeyword("prelude"))
        assertEquals("module", ConsoleSession.headerKeyword("module\nimport A"))
        assertNull(ConsoleSession.headerKeyword("#eval 1 -- import"))
        assertNull(ConsoleSession.headerKeyword("imported := 1"))
        assertNull(ConsoleSession.headerKeyword("def module := 1"))
        assertNull(ConsoleSession.headerKeyword("/- unterminated import"))
    }

    @Test
    fun headersHaveImportLinesAndCommentsOnly() {
        for (h in listOf("", "import Mathlib", "import Mathlib.Tactic\nimport Mathlib.Data.Real.Basic", "-- a comment\nimport Mathlib.Tactic -- the tactics",
            "import Mathlib.Tactic Mathlib.Order.Basic", "\n\nimport Batteries\n\n")) {
            assertNull(h, ConsoleSession.headerProblem(h))
        }
        for (h in listOf("#eval 1", "import Mathlib\ndef x := 1", "import", "import 1abc", "open Nat", "import Mathlib\n/- a block -/")) {
            assertTrue(h, ConsoleSession.headerProblem(h) != null)
        }
        assertTrue(ConsoleSession.imports("-- x\nimport Mathlib"))
        assertFalse(ConsoleSession.imports("-- import Mathlib"))
        assertFalse(ConsoleSession.imports(""))
    }

    @Test
    fun theDraftIsSavedAndAHeaderErrorIsAFailedHeader() {
        val s = session("import Nope", "#eval 1")
        s.draft = "#check Nat"
        s.assign(JSONArray().put(diag(0, 0, "unknown module prefix 'Nope'")), n = 0)
        assertTrue(s.headerFailed)
        val loaded = ConsoleSession.fromJson(JSONObject(s.toJson().toString()))
        assertEquals("#check Nat", loaded.draft)
        assertTrue(loaded.headerFailed)
        s.assign(JSONArray().put(diag(0, 0, "a warning", 2)), n = 0)
        assertFalse(s.headerFailed)
    }
}
