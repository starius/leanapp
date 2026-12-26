package app.leanoffline

import org.json.JSONArray
import org.json.JSONObject

/**
 * A message of Lean for the console's header or one of its commands (an LSP diagnostic), its
 * position relative to the first line of that header or command.
 */
data class ConsoleMessage(
    /** LSP's: 1 error, 2 warning, 3 information, 4 hint */
    val severity: Int,
    val line: Int,
    val character: Int,
    val endLine: Int,
    val endCharacter: Int,
    val text: String,
) {
    fun toJson(): JSONObject = JSONObject()
        .put("severity", severity).put("line", line).put("character", character)
        .put("endLine", endLine).put("endCharacter", endCharacter).put("text", text)

    companion object {
        fun fromJson(j: JSONObject) = ConsoleMessage(
            j.optInt("severity", 1), j.optInt("line"), j.optInt("character"),
            j.optInt("endLine"), j.optInt("endCharacter"), j.optString("text"),
        )
    }
}

/**
 * A command of the console: what the player ran, and Lean's answer to it, if any. [checked]:
 * the answer is from the Lean that runs now, which has the command in its document; otherwise
 * it is a saved answer, and the command waits for Continue. [unconfirmed]: in the last check,
 * Lean did not show that it read the command as one of its own (see [ConsoleSession.assign]);
 * not saved. [setup]: what the code that a lesson or a level put here needs before it.
 */
class ConsoleCommand(
    val text: String,
    var answer: List<ConsoleMessage>? = null,
    var checked: Boolean = false,
    var unconfirmed: Boolean = false,
    val setup: Boolean = false,
)

/**
 * A console session (IMPLEMENTATION.md, "Lean console"): a header (import lines) and the
 * commands run so far, which Lean checks as one document: the header, then the commands. Between
 * two commands are blank lines and [SEPARATOR], two commands that print [MARKER]: Lean prints the
 * first only if it read the command before as one that ends there, so the command after it
 * starts afresh (a command Lean cannot parse does not take the next ones with it). Lean's
 * messages for one version of the document go to the header and to each command by their lines
 * ([assign]).
 *
 * The console keeps the sessions before this one too: its page does (console/src/sessions.js),
 * in the same form as [toJson], without the [history] of what was entered.
 */
class ConsoleSession(
    header: String = "",
    val commands: MutableList<ConsoleCommand> = mutableListOf(),
    /** what the player entered, the most recent last (at most [HISTORY] entries) */
    val history: MutableList<String> = mutableListOf(),
    /** tells the session from others, also in another device's progress file */
    val id: String = newId(),
    /** when it was started (milliseconds since 1970) */
    val started: Long = System.currentTimeMillis(),
    /**
     * the game (`owner/repo`) whose libraries and Lean options the session has, else the console's:
     * the games' modules have the same names (`Game.Levels.…`)
     */
    var game: String? = null,
    /** the lesson or level its code is from ({kind, title}), for the page */
    val origin: JSONObject? = null,
) {
    /** when it was last changed, in milliseconds since 1970 */
    var updated: Long = started
    var header: String = normalize(header)
        set(value) { field = normalize(value) }
    /** Lean's messages at the header, e.g. a module that is not there */
    var headerAnswer: List<ConsoleMessage>? = null
    /** the text in the input, kept with the session (a stopped command goes back there) */
    var draft: String = ""

    /** Whether Lean could not load the header (an error at it, e.g. an unknown module) */
    val headerFailed: Boolean get() = headerAnswer?.any { it.severity == 1 } == true

    /** The document Lean checks: the header and the first [n] commands, with [SEPARATOR] between commands */
    fun document(n: Int = commands.size): String {
        val cs = commands.take(n).map { it.text }
        val body = if (cs.isEmpty()) emptyList() else listOf(cs.joinToString("\n\n$SEPARATOR\n\n"))
        val parts = (if (header.isEmpty()) emptyList() else listOf(header)) + body
        return if (parts.isEmpty()) "" else parts.joinToString("\n\n") + "\n"
    }

    /** The session as a `.lean` file: the header and the commands, separated by blank lines */
    fun export(): String {
        val parts = (if (header.isEmpty()) emptyList() else listOf(header)) + commands.map { it.text }
        return if (parts.isEmpty()) "" else parts.joinToString("\n\n") + "\n"
    }

    /** The first line of each of the first [n] commands in [document] */
    fun startLines(n: Int = commands.size): List<Int> {
        var line = if (header.isEmpty()) 0 else lineCount(header) + 1
        return commands.take(n).map { c -> line.also { line += lineCount(c.text) + 1 + SEPARATOR_LINES + 1 } }
    }

    /**
     * Gives Lean's [diagnostics] (LSP `Diagnostic`s) of the document with the first [n]
     * commands to the header and to these commands, replacing their answers: a message belongs
     * to the command whose lines, with the lines after it up to the next command, contain its
     * start (past the end: the last command), and to the header before the first command. Lean
     * reports a parse error at the end of the command's last token, so an unfinished command gets
     * its own error.
     *
     * Messages that start on the separator's lines are not shown: the markers, and what Lean says
     * when an earlier command ran into the separator. A command after the first is unconfirmed
     * unless the first marker before it is there (as Lean prints it: information, at the start of
     * its line). Without it, Lean may have read the command as part of an earlier one (an unclosed
     * comment, string or «name», a `mutual` block), or found its way back to it: nothing is
     * claimed.
     */
    fun assign(diagnostics: JSONArray, n: Int = commands.size) {
        val starts = startLines(n)
        // the separator after command k: its first line
        val separators = (0 until n - 1).map { k -> starts[k] + lineCount(commands[k].text) + 1 }
        val confirmed = BooleanArray(n)
        val byCommand = List(n) { mutableListOf<ConsoleMessage>() }
        val atHeader = mutableListOf<ConsoleMessage>()
        for (i in 0 until diagnostics.length()) {
            val d = diagnostics.optJSONObject(i) ?: continue
            val range = d.optJSONObject("range") ?: continue
            val start = range.optJSONObject("start") ?: continue
            val end = range.optJSONObject("end") ?: start
            val line = start.optInt("line")
            val sep = separators.indexOfFirst { line >= it && line < it + SEPARATOR_LINES }
            if (sep >= 0) {
                if (line == separators[sep] && start.optInt("character") == 0 &&
                    d.optInt("severity", 1) == 3 && d.optString("message") == MARKER
                ) confirmed[sep + 1] = true
                continue
            }
            val k = starts.indexOfLast { it <= line }
            val base = if (k >= 0) starts[k] else 0
            var text = d.optString("message")
            if (k >= 0) text = endOfInput(text, commands[k].text, line - base, start.optInt("character"))
            val m = ConsoleMessage(
                d.optInt("severity", 1), line - base, start.optInt("character"),
                end.optInt("line", line) - base, end.optInt("character"), text,
            )
            if (k >= 0) byCommand[k] += m else atHeader += m
        }
        headerAnswer = atHeader.sortedWith(ORDER)
        for (k in 0 until n) {
            commands[k].answer = byCommand[k].sortedWith(ORDER)
            commands[k].checked = true
            commands[k].unconfirmed = k > 0 && !confirmed[k]
        }
    }

    /** Adds [text] to the history, unless it is the last entry already */
    fun remember(text: String) {
        val t = normalize(text)
        if (t.isEmpty() || history.lastOrNull() == t) return
        history += t
        while (history.size > HISTORY) history.removeAt(0)
    }

    fun toJson(): JSONObject = JSONObject()
        .put("format", FORMAT)
        .put("id", id)
        .put("started", started)
        .put("updated", updated)
        .put("game", game ?: JSONObject.NULL)
        .put("origin", origin ?: JSONObject.NULL)
        .put("header", header)
        .put("headerAnswer", headerAnswer?.let { a -> JSONArray(a.map { it.toJson() }) } ?: JSONObject.NULL)
        .put("commands", JSONArray(commands.map { c ->
            JSONObject().put("text", c.text)
                .put("answer", c.answer?.let { a -> JSONArray(a.map { it.toJson() }) } ?: JSONObject.NULL)
                .apply { if (c.setup) put("setup", true) }
        }))
        .put("history", JSONArray(history))
        .put("draft", draft)

    companion object {
        const val FORMAT = 1
        const val HISTORY = 100
        /** What the separator's commands print */
        const val MARKER = "«console»"
        /** Between two commands of the document, with a blank line before and after (see [assign]) */
        const val SEPARATOR = "#print \"$MARKER\"\n#print \"$MARKER\""
        private const val SEPARATOR_LINES = 2
        private const val NEXT_IS_SEPARATOR = "unexpected token '#print'; expected"

        /**
         * Lean's message [text] at [line], [character] of [command], as it would be if the command
         * were the last: an unfinished command meets the separator's `#print`, where at the end of
         * the document Lean says "unexpected end of input". Not if the command has a `#print` of its
         * own from there on (a plain search: such a message keeps Lean's words).
         */
        internal fun endOfInput(text: String, command: String, line: Int, character: Int): String {
            if (!text.startsWith(NEXT_IS_SEPARATOR)) return text
            val lines = command.lines()
            val offset = if (line >= lines.size) command.length
            else lines.take(line).sumOf { it.length + 1 } + minOf(character, lines[line].length)
            if (command.indexOf("#print", offset) >= 0) return text
            return "unexpected end of input; expected" + text.removePrefix(NEXT_IS_SEPARATOR)
        }

        /** by position, then errors first */
        private val ORDER = compareBy<ConsoleMessage>({ it.line }, { it.character }, { it.severity })

        /** Line ends as `\n`, no trailing white space or blank lines, no leading blank lines */
        fun normalize(text: String): String =
            text.replace("\r\n", "\n").replace('\r', '\n').trimEnd().lines().dropWhile { it.isBlank() }.joinToString("\n")

        fun lineCount(text: String): Int = if (text.isEmpty()) 0 else text.count { it == '\n' } + 1

        private fun newId() = java.util.UUID.randomUUID().toString()

        /**
         * A saved session: its answers are saved ones, every command waits for Continue. One that
         * was saved before sessions had an id and times gets them.
         */
        fun fromJson(j: JSONObject): ConsoleSession {
            fun answer(a: JSONArray?) = a?.let { (0 until it.length()).map { i -> ConsoleMessage.fromJson(it.getJSONObject(i)) } }
            val cs = j.optJSONArray("commands") ?: JSONArray()
            val hs = j.optJSONArray("history") ?: JSONArray()
            return ConsoleSession(
                j.optString("header"),
                (0 until cs.length()).map { cs.getJSONObject(it) }
                    .map { ConsoleCommand(normalize(it.optString("text")), answer(it.optJSONArray("answer")), setup = it.optBoolean("setup")) }
                    .filter { it.text.isNotEmpty() }.toMutableList(),
                (0 until hs.length()).map { hs.optString(it) }.filter { it.isNotEmpty() }.takeLast(HISTORY).toMutableList(),
                id = j.optString("id").ifEmpty { newId() },
                started = j.optLong("started").takeIf { it > 0 } ?: System.currentTimeMillis(),
                game = if (j.isNull("game")) null else j.optString("game").ifEmpty { null },
                origin = j.optJSONObject("origin"),
            ).apply {
                updated = maxOf(started, j.optLong("updated"))
                headerAnswer = answer(j.optJSONArray("headerAnswer"))
                draft = j.optString("draft")
            }
        }

        private val IMPORT = Regex("""import(\s+[\p{L}_][\p{L}\p{N}_'!?.]*)+""")
        private val HEADER_KEYWORD = Regex("""^(import|prelude|module)(?![\p{L}\p{N}_'!?.])""")

        /**
         * The header keyword (`import`, `prelude`, `module`) a command starts with, after
         * comments, if any: Lean reads it as part of the header when the command comes first
         */
        fun headerKeyword(text: String): String? {
            var t = text
            while (true) {
                t = t.trimStart()
                t = when {
                    t.startsWith("--") -> t.substringAfter('\n', "")
                    t.startsWith("/-") -> {
                        val end = t.indexOf("-/", 2)
                        if (end < 0) return null else t.substring(end + 2)
                    }
                    else -> break
                }
            }
            return HEADER_KEYWORD.find(t)?.groupValues?.get(1)
        }

        /**
         * Why [header] cannot be the console's header, or null: it may have import lines, line
         * comments and blank lines only.
         */
        fun headerProblem(header: String): String? {
            for (line in normalize(header).lines()) {
                val l = line.trim().let { t -> if (t.startsWith("--")) "" else t.substringBefore(" --").trim() }
                if (l.isNotEmpty() && !IMPORT.matches(l)) return "Only import lines and comments: $line"
            }
            return null
        }

        /** Whether [header] imports anything (and so needs the console's libraries) */
        fun imports(header: String): Boolean = normalize(header).lines().any { it.trim().startsWith("import") }
    }
}
