package app.leanoffline

import java.io.File

/**
 * Which Lean document checks a level. lean4game's server writes each level's check into a
 * document of its own (the level's source file), so going to another level starts a new Lean
 * worker that loads all the imports again: for a game with Mathlib, the longest part of a check.
 *
 * Here the levels whose sources import the same modules share one document: going to another
 * of them changes the document's text, and Lean keeps the imports it has loaded, as the text only
 * changes after them. (Were Lean to load them again, the check would only take longer.) The
 * document's file is that of the game module with the smallest name among those importing the
 * same modules: a real file of the game, which these imports cannot reach (the game's build would
 * have an import cycle). The name of the main module is otherwise only visible in Lean's
 * generated (hygienic) names.
 *
 * Header syntax other than plain `import M` lines, blank lines and line comments (block
 * comments, `prelude`, `module`, several imports on a line, ...) keeps the level in a document of
 * its own, as lean4game does. tools/check_level.py implements the same rules for the gates.
 */
object LevelHeaders {
    private val IMPORT = Regex("""import[ \t]+([^\s]+?)[ \t]*(--.*)?""")
    private val UNSUPPORTED = Regex("""(import|prelude|module|public|private|meta|/-)\b.*|/-.*""")

    /**
     * The header of a Lean source: its text up to the first character of its first command, if
     * it consists only of `import M` lines, blank lines and line comments; otherwise null.
     */
    fun header(source: String): String? {
        var start = 0
        while (start < source.length) {
            val end = source.indexOf('\n', start).let { if (it < 0) source.length else it + 1 }
            val line = source.substring(start, end).trimEnd('\n', '\r')
            val text = line.trim()
            when {
                text.isEmpty() || text.startsWith("--") -> {}
                IMPORT.matches(text) -> {}
                UNSUPPORTED.matches(text) -> return null
                else -> return source.substring(0, start + (line.length - line.trimStart().length))
            }
            start = end
        }
        return null // no command at all: not a level
    }

    /** The modules imported by a source whose [header] is supported, in their order; else null */
    fun imports(source: String): List<String>? = header(source)?.lineSequence()
        ?.mapNotNull { IMPORT.matchEntire(it.trim())?.groupValues?.get(1) }?.toList()

    /** `Game.Levels.World.L01` for `game/Game/Levels/World/L01.lean` */
    fun moduleOf(gameDir: File, file: File): String =
        file.relativeTo(gameDir).path.removeSuffix(".lean").replace(File.separatorChar, '.')
}

/** The shared documents of one game, see [LevelHeaders] */
class GameDocuments(private val gameDir: File) {
    /** For each list of imports, the file of the game module with the smallest name that has it */
    private val canonical: Map<List<String>, File> by lazy {
        val files = (gameDir.resolve("Game").walkTopDown().filter { it.isFile && it.name.endsWith(".lean") } +
            sequenceOf(gameDir.resolve("Game.lean")).filter { it.isFile })
        val byImports = HashMap<List<String>, Pair<String, File>>()
        for (f in files) {
            val imports = LevelHeaders.imports(f.readText()) ?: continue
            val module = LevelHeaders.moduleOf(gameDir, f)
            val old = byImports[imports]
            if (old == null || module < old.first) byImports[imports] = module to f
        }
        byImports.mapValues { it.value.second }
    }

    /**
     * The document for the level whose source is [source] in [sourceFile]: a key equal for the
     * levels that share it, and the file whose URI it has.
     */
    fun documentFor(source: String, sourceFile: File): Pair<String, File> {
        val imports = LevelHeaders.imports(source)
        val file = imports?.let { canonical[it] } ?: return "module:${sourceFile.path}" to sourceFile
        return "imports:${imports.joinToString(" ")}" to file
    }
}
