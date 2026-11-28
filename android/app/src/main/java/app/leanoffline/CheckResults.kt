package app.leanoffline

import org.json.JSONArray
import org.json.JSONObject

/**
 * A proof check that Lean stopped without reporting an error.
 *
 * Lean v4.36 can lose the error of a failing command: when a game declares a tactic with the
 * syntax of a built-in one, every use of it parses two ways, and the error of the alternative
 * that fails is dropped. The tactic block then stops at that command without any message, and
 * the result only has "declaration uses `sorry`" (the proof is incomplete), shown with the last
 * command. (The games' tactics are given priority over the built-in ones in this build, see
 * content/patches; this is the fallback for any other case.)
 *
 * Such a result is recognizable: goals remain after the last command but no command has an
 * error. A proof with goals left otherwise always has the error "unsolved goals" (which the
 * game server hides, but which makes the check not `completedWithWarnings`), and Lean does not
 * reach that check when it stopped earlier. Which command Lean stopped at is not known (the
 * commands from that one on show the goals from before it, but a command that changes nothing
 * does too), so the last command, usually the one just entered, gets an error that says Lean
 * stopped at it or at an earlier one. That also makes the client treat the last command as
 * failed. The warning about `sorry` is dropped unless the player wrote a `sorry` or `admit`.
 */
object CheckResults {
    private const val SORRY_WARNING = "declaration uses `sorry`"

    /**
     * Returns RESULT (a `Game.checkProof` result for the commands TACTICS) with the error
     * MESSAGE at the last command if Lean stopped without an error; otherwise unchanged.
     */
    fun explainSilentStop(result: JSONObject, tactics: List<String>, message: String): JSONObject {
        val steps = result.optJSONArray("steps") ?: return result
        val n = steps.length()
        if (n < 2 || !result.optBoolean("completedWithWarnings", false)) return result
        if (hasError(steps)) return result
        if ((steps.getJSONObject(n - 1).optJSONArray("goals")?.length() ?: 0) == 0) return result

        // the last command's first line, counted from the first command (the line of a diagnostic)
        var line = 0
        for (i in 1 until n - 1) line += steps.getJSONObject(i).optString("tactic").split('\n').size
        val error = JSONObject().put("severity", 1).put("message", message)
            .put("line", line).put("character", 0)
        val keepSorry = tactics.any { writesSorry(it) }
        for (i in 0 until n) {
            val step = steps.getJSONObject(i)
            val diags = step.optJSONArray("diagnostics") ?: JSONArray()
            val kept = JSONArray()
            for (j in 0 until diags.length()) {
                val d = diags.getJSONObject(j)
                if (!isSorryWarning(d) || keepSorry) kept.put(d)
            }
            if (i == n - 1) kept.put(error)
            step.put("diagnostics", kept)
        }
        result.put("completed", false)
        result.put("completedWithWarnings", false)
        return result
    }

    /**
     * Test builds only (the test hook `loseError`): makes RESULT look as if Lean had lost the
     * errors whose message contains TEXT, as Lean v4.36 does (see above): they are removed, and
     * if no other error is left, the last command gets the warning about `sorry` and the check
     * counts as completed with warnings.
     */
    fun loseError(result: JSONObject, text: String): JSONObject {
        val steps = result.optJSONArray("steps") ?: return result
        var lost = false
        for (i in 0 until steps.length()) {
            val step = steps.getJSONObject(i)
            val diags = step.optJSONArray("diagnostics") ?: continue
            val kept = JSONArray()
            for (j in 0 until diags.length()) {
                val d = diags.getJSONObject(j)
                if (d.optInt("severity") == 1 && d.optString("message").contains(text)) lost = true
                else kept.put(d)
            }
            step.put("diagnostics", kept)
        }
        if (!lost || hasError(steps) || steps.length() == 0) return result
        val last = steps.getJSONObject(steps.length() - 1)
        val diags = last.optJSONArray("diagnostics") ?: JSONArray().also { last.put("diagnostics", it) }
        diags.put(JSONObject().put("severity", 2).put("message", SORRY_WARNING).put("line", 0).put("character", 0))
        result.put("completed", false)
        result.put("completedWithWarnings", true)
        return result
    }

    private fun hasError(steps: JSONArray): Boolean {
        for (i in 0 until steps.length()) {
            val diags = steps.getJSONObject(i).optJSONArray("diagnostics") ?: continue
            for (j in 0 until diags.length()) {
                if (diags.getJSONObject(j).optInt("severity") == 1) return true
            }
        }
        return false
    }

    private fun isSorryWarning(d: JSONObject) =
        d.optInt("severity") == 2 && d.optString("message").startsWith(SORRY_WARNING)

    /**
     * Drops repeated diagnostics of a step: the same severity and message at the same position.
     * A game's tactic can elaborate the player's term several times (Robo's `by_cases` puts the
     * proposition into its expansion three times), and Lean then reports the same error for each.
     */
    fun dropDuplicates(result: JSONObject): JSONObject {
        val steps = result.optJSONArray("steps") ?: return result
        for (i in 0 until steps.length()) {
            val step = steps.getJSONObject(i)
            val diags = step.optJSONArray("diagnostics") ?: continue
            val seen = HashSet<String>()
            val kept = JSONArray()
            for (j in 0 until diags.length()) {
                val d = diags.getJSONObject(j)
                val key = listOf(d.optInt("severity"), d.optString("message"), d.optInt("line"),
                    d.optInt("character")).joinToString("\u0000")
                if (seen.add(key)) kept.put(d)
            }
            if (kept.length() != diags.length()) step.put("diagnostics", kept)
        }
        return result
    }

    private val IDENT_CHAR = Regex("[\\p{L}\\p{N}_'!?.]")

    /** Whether the command uses `sorry` or `admit` itself (not in a comment, string or name) */
    fun writesSorry(command: String): Boolean {
        val code = StringBuilder()
        var i = 0
        var depth = 0  // nesting of /- ... -/
        while (i < command.length) {
            val c = command[i]
            val next = command.getOrNull(i + 1)
            when {
                depth > 0 && c == '-' && next == '/' -> { depth--; i += 2; code.append(' ') }
                c == '/' && next == '-' -> { depth++; i += 2 }
                depth > 0 -> i++
                c == '-' && next == '-' -> { while (i < command.length && command[i] != '\n') i++ }
                c == '"' -> {
                    i++
                    while (i < command.length && command[i] != '"') i += if (command[i] == '\\') 2 else 1
                    i++
                    code.append(' ')
                }
                else -> { code.append(c); i++ }
            }
        }
        val s = code.toString()
        for (word in listOf("sorry", "admit")) {
            var at = s.indexOf(word)
            while (at >= 0) {
                val before = s.getOrNull(at - 1)
                val after = s.getOrNull(at + word.length)
                val alone = (before == null || !IDENT_CHAR.matches(before.toString())) &&
                    (after == null || !IDENT_CHAR.matches(after.toString()))
                if (alone) return true
                at = s.indexOf(word, at + 1)
            }
        }
        return false
    }
}
