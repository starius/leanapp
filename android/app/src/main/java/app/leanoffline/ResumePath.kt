package app.leanoffline

import java.io.File

/**
 * The page the app opens on: the client's last page (the list of games, a game's world map, a
 * world's introduction or conclusion, a level, or the reading course), so a player continues
 * where they were
 * after Android ended the app. Only these routes are kept, and only in the shape the client
 * writes them: `/`, `/g/OWNER/REPO`, `/g/OWNER/REPO/WORLD`, `/g/OWNER/REPO/WORLD/LEVEL` and
 * `/g/OWNER/REPO/WORLD/conclusion`, and `/reading/index.html`. The client writes worlds in
 * lowercase. The reader keeps its own lesson bookmark in local storage.
 */
object ResumePath {
    const val HOME = "/"
    const val READING = "/reading/index.html"
    private const val MAX = 300
    /** a route segment as the client writes it: no escapes, not `.` or `..` */
    private val SEGMENT = Regex("[A-Za-z0-9_-][A-Za-z0-9_.-]{0,99}")
    private val LEVEL = Regex("[1-9][0-9]{0,3}|0|conclusion")

    /** The route to remember for an app page's (encoded) PATH, or null for any other page. */
    fun toSave(path: String?): String? {
        if (path == null || path.length > MAX) return null
        if (path == HOME || path == READING) return path
        val s = segments(path) ?: return null
        return "/g/" + s.joinToString("/")
    }

    private fun segments(path: String): List<String>? {
        if (!path.startsWith("/g/")) return null
        val parts = path.removePrefix("/g/").removeSuffix("/").split("/")
        if (parts.size !in 2..4) return null
        if (parts.any { !SEGMENT.matches(it) }) return null
        if (parts.size == 4 && !LEVEL.matches(parts[3])) return null
        return parts
    }

    /**
     * Where to open, given the SAVED route: the same page if its game is in the catalog ([gameDir]
     * gives a game's folder by owner and repository, or null) and its world and level still
     * exist; the game's world map if they do not (e.g. after an update) or the game is not
     * installed yet; otherwise the list of games.
     */
    fun resolve(saved: String?, gameDir: (owner: String, repo: String) -> File?): String {
        val route = toSave(saved) ?: return HOME
        if (route == HOME || route == READING) return route
        val s = segments(route) ?: return HOME
        val dir = gameDir(s[0], s[1]) ?: return HOME
        val game = "/g/${s[0]}/${s[1]}"
        if (s.size == 2) return game
        // the level files, e.g. level__Babylon__5.json: a world exists if it has a first level
        val files = File(dir, ".lake/gamedata").list()?.map { it.lowercase() }?.toSet() ?: return game
        val level = s.getOrNull(3)?.toIntOrNull()?.takeIf { it > 0 } ?: 1
        val name = "level__${s[2].lowercase()}__$level.json"
        return if (name in files) route else game
    }
}
