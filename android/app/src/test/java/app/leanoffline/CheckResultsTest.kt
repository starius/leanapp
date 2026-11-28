package app.leanoffline

import org.json.JSONArray
import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class CheckResultsTest {
    private val msg = "STOPPED"
    private val sorryWarning = diag(2, "declaration uses `sorry`")

    private fun diag(severity: Int, message: String, line: Int = 0) =
        JSONObject().put("severity", severity).put("message", message).put("line", line).put("character", 0)

    private fun goal(type: String) =
        JSONObject().put("type", type).put("hyps", JSONArray()).put("hints", JSONArray())

    private fun step(tactic: String, goals: List<String>, vararg diags: JSONObject) =
        JSONObject().put("tactic", tactic).put("goals", JSONArray(goals.map { goal(it) }))
            .put("diagnostics", JSONArray(diags.toList()))

    private fun result(completedWithWarnings: Boolean, vararg steps: JSONObject) =
        JSONObject().put("steps", JSONArray(steps.toList())).put("completed", false)
            .put("completedWithWarnings", completedWithWarnings)

    private fun messages(r: JSONObject, i: Int): List<Pair<Int, String>> {
        val d = r.getJSONArray("steps").getJSONObject(i).getJSONArray("diagnostics")
        return (0 until d.length()).map { d.getJSONObject(it).getInt("severity") to d.getJSONObject(it).getString("message") }
    }

    @Test fun stoppedAtTheLastCommand() {
        // Robo Babylon 5: `trans ...` leaves three goals, `by_cases h : Even i` stops silently
        val goals = listOf("B", "C", "D")
        val r = CheckResults.explainSilentStop(result(true,
            step("", listOf("A")),
            step("trans x", goals),
            step("by_cases h : Even i", goals, sorryWarning)),
            listOf("trans x", "by_cases h : Even i"), msg)
        assertEquals(listOf(1 to msg), messages(r, 2))
        assertEquals(emptyList<Pair<Int, String>>(), messages(r, 1))
        assertEquals(1, r.getJSONArray("steps").getJSONObject(2).getJSONArray("diagnostics").getJSONObject(0).getInt("line"))
        assertFalse(r.getBoolean("completed"))
        assertFalse(r.getBoolean("completedWithWarnings"))
    }

    @Test fun stoppedAtTheFirstCommand() {
        val r = CheckResults.explainSilentStop(result(true,
            step("", listOf("A")),
            step("rw [zzz]", listOf("A"), sorryWarning)), listOf("rw [zzz]"), msg)
        assertEquals(listOf(1 to msg), messages(r, 1))
    }

    @Test fun severalCommandsAfterTheStop() {
        // Lean may have stopped at command 2 (commands 2 and 3 show the goals of command 1):
        // the error goes to the last command, which the client then treats as failed
        val r = CheckResults.explainSilentStop(result(true,
            step("", listOf("A")),
            step("intro x\nintro y", listOf("B")),
            step("rw [zzz]", listOf("B")),
            step("simp", listOf("B"), sorryWarning)),
            listOf("intro x\nintro y", "rw [zzz]", "simp"), msg)
        assertEquals(emptyList<Pair<Int, String>>(), messages(r, 1))
        assertEquals(emptyList<Pair<Int, String>>(), messages(r, 2))
        assertEquals(listOf(1 to msg), messages(r, 3))
        assertEquals(3, r.getJSONArray("steps").getJSONObject(3).getJSONArray("diagnostics").getJSONObject(0).getInt("line"))
    }

    @Test fun aCommandThatChangesNothingBeforeTheStop() {
        // `skip` leaves the goals as they are; it is not blamed
        val r = CheckResults.explainSilentStop(result(true,
            step("", listOf("A")),
            step("intro x", listOf("B")),
            step("skip", listOf("B")),
            step("rw [zzz]", listOf("B"), sorryWarning)),
            listOf("intro x", "skip", "rw [zzz]"), msg)
        assertEquals(emptyList<Pair<Int, String>>(), messages(r, 2))
        assertEquals(listOf(1 to msg), messages(r, 3))
        assertEquals(2, r.getJSONArray("steps").getJSONObject(3).getJSONArray("diagnostics").getJSONObject(0).getInt("line"))
    }

    @Test fun anEarlierSorryKeepsTheWarning() {
        val r = CheckResults.explainSilentStop(result(true,
            step("", listOf("A", "B")),
            step("sorry", listOf("B")),
            step("rw [zzz]", listOf("B"), sorryWarning)),
            listOf("sorry", "rw [zzz]"), msg)
        assertEquals(listOf(2 to "declaration uses `sorry`", 1 to msg), messages(r, 2))
    }

    @Test fun errorsAreLeftAsTheyAre() {
        val before = result(true,
            step("", listOf("A")),
            step("rw [h]", listOf("A"), diag(1, "Unknown identifier `h`")))
        val r = CheckResults.explainSilentStop(JSONObject(before.toString()), listOf("rw [h]"), msg)
        assertEquals(before.toString(), r.toString())
    }

    @Test fun incompleteProofsAreLeftAsTheyAre() {
        // goals left: the hidden "unsolved goals" error makes the check not completedWithWarnings
        val before = result(false, step("", listOf("A")), step("intro x", listOf("B")))
        val r = CheckResults.explainSilentStop(JSONObject(before.toString()), listOf("intro x"), msg)
        assertEquals(before.toString(), r.toString())
    }

    @Test fun completedProofsAreLeftAsTheyAre() {
        val withSorry = result(true, step("", listOf("A")), step("sorry", emptyList(), sorryWarning))
        val r = CheckResults.explainSilentStop(JSONObject(withSorry.toString()), listOf("sorry"), msg)
        assertEquals(withSorry.toString(), r.toString())
    }

    @Test fun theTestHookLosesAnError() {
        // what the device test uses: a reported error made lost, then explained
        val reported = result(false,
            step("", listOf("A")),
            step("intro x", listOf("B")),
            step("rw [zzz]", listOf("B"), diag(1, "Unknown identifier `zzz`", line = 1)))
        val lost = CheckResults.loseError(reported, "Unknown identifier")
        assertEquals(listOf(2 to "declaration uses `sorry`"), messages(lost, 2))
        assertTrue(lost.getBoolean("completedWithWarnings"))
        assertFalse(lost.getBoolean("completed"))
        val r = CheckResults.explainSilentStop(lost, listOf("intro x", "rw [zzz]"), msg)
        assertEquals(listOf(1 to msg), messages(r, 2))
        assertFalse(r.getBoolean("completedWithWarnings"))
    }

    @Test fun theTestHookKeepsOtherErrors() {
        val reported = result(false,
            step("", listOf("A")),
            step("rw [h]", listOf("A"), diag(1, "Unknown identifier `zzz`"), diag(1, "rewrite failed")))
        val lost = CheckResults.loseError(reported, "Unknown identifier")
        assertEquals(listOf(1 to "rewrite failed"), messages(lost, 1))
        assertFalse(lost.getBoolean("completedWithWarnings"))
    }

    @Test fun duplicatesAreDropped() {
        val unknown = diag(1, "Unknown identifier `i`", line = 1)
        val r = CheckResults.dropDuplicates(result(false,
            step("", listOf("A")),
            step("by_cases h : Even i", listOf("A"), unknown, JSONObject(unknown.toString()),
                diag(1, "Unknown identifier `i`", line = 2), JSONObject(unknown.toString()))))
        // the same message elsewhere is kept, and the order
        assertEquals(listOf(1 to "Unknown identifier `i`", 1 to "Unknown identifier `i`"), messages(r, 1))
        assertEquals(listOf(1, 2), (0 until 2).map {
            r.getJSONArray("steps").getJSONObject(1).getJSONArray("diagnostics").getJSONObject(it).getInt("line") })
    }

    @Test fun sorryAsAToken() {
        assertTrue(CheckResults.writesSorry("sorry"))
        assertTrue(CheckResults.writesSorry("exact sorry"))
        assertTrue(CheckResults.writesSorry("· admit"))
        assertTrue(CheckResults.writesSorry("have h : P := by sorry"))
        assertTrue(CheckResults.writesSorry("/- a /- nested -/ comment -/ sorry"))
        assertFalse(CheckResults.writesSorry("-- sorry\nexact h"))
        assertFalse(CheckResults.writesSorry("/- sorry -/ rfl"))
        assertFalse(CheckResults.writesSorry("simp [\"sorry\"]"))
        assertFalse(CheckResults.writesSorry("simp [\"a \\\" sorry\"]"))
        assertFalse(CheckResults.writesSorry("exact sorry_lemma"))
        assertFalse(CheckResults.writesSorry("exact Foo.sorry"))
        assertFalse(CheckResults.writesSorry("exact sorry'"))
        assertFalse(CheckResults.writesSorry("exact admitted"))
    }
}
