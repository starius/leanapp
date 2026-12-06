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
 * it is a saved answer, and the command waits for Continue.
 */
class ConsoleCommand(val text: String, var answer: List<ConsoleMessage>? = null, var checked: Boolean = false)

/**
 * A console session (IMPLEMENTATION.md, "Lean console"): a header (import lines) and the
 * commands run so far, which Lean checks as one document: the header, then the commands,
 * separated by blank lines. Lean's messages for one version of the document go to the header
 * and to each command by their lines ([assign]).
 */
class ConsoleSession(
    header: String = "",
    val commands: MutableList<ConsoleCommand> = mutableListOf(),
    /** what the player entered, the most recent last (at most [HISTORY] entries) */
    val history: MutableList<String> = mutableListOf(),
) {
    var header: String = normalize(header)
        set(value) { field = normalize(value) }
    /** Lean's messages at the header, e.g. a module that is not there */
    var headerAnswer: List<ConsoleMessage>? = null
    /** the text in the input, kept with the session (a stopped command goes back there) */
    var draft: String = ""

    /** Whether Lean could not load the header (an error at it, e.g. an unknown module) */
    val headerFailed: Boolean get() = headerAnswer?.any { it.severity == 1 } == true

    /** The document with the header and the first [n] commands */
    fun document(n: Int = commands.size): String {
        val parts = (if (header.isEmpty()) emptyList() else listOf(header)) + commands.take(n).map { it.text }
        return if (parts.isEmpty()) "" else parts.joinToString("\n\n") + "\n"
    }

    /** The first line of each of the first [n] commands in [document] */
    fun startLines(n: Int = commands.size): List<Int> {
        var line = if (header.isEmpty()) 0 else lineCount(header) + 1
        return commands.take(n).map { c -> line.also { line += lineCount(c.text) + 1 } }
    }

    /**
     * Gives Lean's [diagnostics] (LSP `Diagnostic`s) of the document with the first [n]
     * commands to the header and to these commands, replacing their answers: a message belongs
     * to the command whose lines, with the blank line after it, contain its start (past the end:
     * the last command), and to the header before the first command. Lean reports a parse error
     * at the end of the command's last token, so an unfinished command gets its own error.
     */
    fun assign(diagnostics: JSONArray, n: Int = commands.size) {
        val starts = startLines(n)
        val byCommand = List(n) { mutableListOf<ConsoleMessage>() }
        val atHeader = mutableListOf<ConsoleMessage>()
        for (i in 0 until diagnostics.length()) {
            val d = diagnostics.optJSONObject(i) ?: continue
            val range = d.optJSONObject("range") ?: continue
            val start = range.optJSONObject("start") ?: continue
            val end = range.optJSONObject("end") ?: start
            val line = start.optInt("line")
            val k = starts.indexOfLast { it <= line }
            val base = if (k >= 0) starts[k] else 0
            val m = ConsoleMessage(
                d.optInt("severity", 1), line - base, start.optInt("character"),
                end.optInt("line", line) - base, end.optInt("character"), d.optString("message"),
            )
            if (k >= 0) byCommand[k] += m else atHeader += m
        }
        headerAnswer = atHeader.sortedWith(ORDER)
        for (k in 0 until n) {
            commands[k].answer = byCommand[k].sortedWith(ORDER)
            commands[k].checked = true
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
        .put("header", header)
        .put("headerAnswer", headerAnswer?.let { a -> JSONArray(a.map { it.toJson() }) } ?: JSONObject.NULL)
        .put("commands", JSONArray(commands.map { c ->
            JSONObject().put("text", c.text)
                .put("answer", c.answer?.let { a -> JSONArray(a.map { it.toJson() }) } ?: JSONObject.NULL)
        }))
        .put("history", JSONArray(history))
        .put("draft", draft)

    companion object {
        const val FORMAT = 1
        const val HISTORY = 100
        /** by position, then errors first */
        private val ORDER = compareBy<ConsoleMessage>({ it.line }, { it.character }, { it.severity })

        /** Line ends as `\n`, no trailing white space or blank lines, no leading blank lines */
        fun normalize(text: String): String =
            text.replace("\r\n", "\n").replace('\r', '\n').trimEnd().lines().dropWhile { it.isBlank() }.joinToString("\n")

        fun lineCount(text: String): Int = if (text.isEmpty()) 0 else text.count { it == '\n' } + 1

        /** A saved session: its answers are saved ones, every command waits for Continue */
        fun fromJson(j: JSONObject): ConsoleSession {
            fun answer(a: JSONArray?) = a?.let { (0 until it.length()).map { i -> ConsoleMessage.fromJson(it.getJSONObject(i)) } }
            val cs = j.optJSONArray("commands") ?: JSONArray()
            val hs = j.optJSONArray("history") ?: JSONArray()
            return ConsoleSession(
                j.optString("header"),
                (0 until cs.length()).map { cs.getJSONObject(it) }
                    .map { ConsoleCommand(normalize(it.optString("text")), answer(it.optJSONArray("answer")), checked = false) }
                    .filter { it.text.isNotEmpty() }.toMutableList(),
                (0 until hs.length()).map { hs.optString(it) }.filter { it.isNotEmpty() }.takeLast(HISTORY).toMutableList(),
            ).apply {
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
