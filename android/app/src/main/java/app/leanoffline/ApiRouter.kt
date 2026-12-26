package app.leanoffline

import android.util.Log
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.io.IOException

/** An HTTP-like response for the WebView. */
class ApiResponse(val status: Int, val body: ByteArray?, val contentType: String = "application/json") {
    companion object {
        fun json(status: Int, value: Any): ApiResponse =
            ApiResponse(status, value.toString().toByteArray(Charsets.UTF_8))

        fun error(status: Int, message: String) = json(status, JSONObject().put("error", message))

        fun file(f: File, contentType: String = "application/json"): ApiResponse =
            if (f.isFile) ApiResponse(200, f.readBytes(), contentType) else error(404, "Not found")
    }
}

/**
 * The routes of lean4game's Node server (`server/src/index.ts`, v4.36.0) that the client
 * uses, answered locally from the installed content and the Lean engine.
 */
class ApiRouter(
    private val games: () -> List<GameEntry>,
    private val lean: LeanServer,
    /** starts installing a game's libraries in the background when the game is opened */
    private val prefetch: (GameEntry) -> Unit,
    /** a file of the APK's assets, null if there is none */
    private val asset: (String) -> ByteArray? = { null },
    /** the Lean console, whose session the progress file has */
    private val console: () -> ConsoleEngine? = { null },
) {

    private fun findGame(owner: String, repo: String): GameEntry? =
        games().firstOrNull { it.owner.equals(owner, true) && it.repo.equals(repo, true) }

    fun handle(method: String, rawPath: String, body: String?): ApiResponse = try {
        route(method, rawPath.substringBefore('?'), body)
    } catch (e: ApiError) {
        ApiResponse.error(e.status, e.message ?: "error")
    } catch (e: Exception) {
        Log.e(TAG, "$method $rawPath failed", e)
        ApiResponse.error(500, "${e.javaClass.simpleName}: ${e.message}")
    }

    private fun route(method: String, path: String, body: String?): ApiResponse {
        val s = path.trim('/').split('/').map { android.net.Uri.decode(it) }
        if (s.firstOrNull() != "api") return ApiResponse.error(404, "Not found")
        val p = s.drop(1)
        return when {
            method == "GET" && p == listOf("games") -> ApiResponse.json(200, listGames())
            method == "GET" && p == listOf("config") -> ApiResponse.json(200, JSONObject().put("announcements", JSONArray()))
            method == "GET" && p == listOf("load") -> ApiResponse.json(200, JSONObject().put("memory", 0).put("cpu", 0))
            // the app's About page (client/zz-app-texts.patch) and the license texts it links to
            method == "GET" && p == listOf("credits") -> ApiResponse.json(200, credits())
            method == "GET" && p == listOf("notices") ->
                asset("notices.txt")?.let { ApiResponse(200, it, "text/plain") } ?: ApiResponse.error(404, "Not found")
            p.firstOrNull() == "data" && method == "GET" && p.size >= 4 -> data(p)
            p.firstOrNull() == "i18n" && method == "GET" && p.size == 4 -> {
                val g = findGame(p[1], p[2]) ?: return ApiResponse.error(404, "Game not found")
                val f = LeanServer.safeChild(File(g.dir, ".i18n"), "${p[3]}/Game.json")
                    ?: return ApiResponse.error(404, "Not found")
                ApiResponse.file(f)
            }
            // the console's session, for the progress file (the sessions before it are in the page's
            // local storage, console/src/sessions.js); an import that replaces it clears it
            method == "GET" && p == listOf("console") ->
                ApiResponse.json(200, console()?.saved() ?: return ApiResponse.error(404, "Not found"))
            method == "POST" && p == listOf("console", "clear") -> {
                val engine = console() ?: return ApiResponse.error(404, "Not found")
                engine.clear()
                ApiResponse.json(200, engine.saved())
            }
            p.firstOrNull() == "lean" -> leanRoute(method, p.drop(1), body)
            p.firstOrNull() == "import" -> ApiResponse.error(404, "Importing games is not available in the offline app")
            else -> ApiResponse.error(404, "Not found")
        }
    }

    private fun listGames(): JSONArray {
        val arr = JSONArray()
        for (g in games()) {
            val gj = File(g.dir, ".lake/gamedata/game.json")
            val data = try { JSONObject(gj.readText()) } catch (_: Exception) { continue }
            arr.put(
                JSONObject()
                    .put("owner", g.owner)
                    .put("repo", g.repo)
                    .put("featured", true)
                    .put("tile", data.opt("tile") ?: JSONObject.NULL)
                    .put("settings", data.opt("settings") ?: JSONObject.NULL)
                    // the client shows a heading before a group's first game (a null puts no key)
                    .put("group", g.group),
            )
        }
        return arr
    }

    /** A game's credits for the client: content/games.json's, with its title */
    private fun gameCredits(g: GameEntry): JSONObject? =
        g.credits?.let { JSONObject(it.toString()).put("title", g.title) }

    /** The About page: the games' credits, and those of the app's other parts (credits/make_credits.py) */
    private fun credits(): JSONObject {
        val list = JSONArray()
        for (g in games()) gameCredits(g)?.let { list.put(it.put("id", g.id)) }
        val groups = asset("credits.json")?.let { JSONObject(it.decodeToString()).optJSONArray("groups") }
        return JSONObject().put("games", list).put("groups", groups ?: JSONArray())
    }

    private fun data(p: List<String>): ApiResponse {
        val g = findGame(p[1], p[2]) ?: return ApiResponse.error(404, "Game not found")
        val gd = File(g.dir, ".lake/gamedata")
        val rest = p.drop(3)
        fun child(name: String) = LeanServer.safeChild(gd, name)?.let { ApiResponse.file(it) } ?: ApiResponse.error(404, "Not found")
        return when {
            rest == listOf("game") -> {
                prefetch(g)
                val credits = gameCredits(g)
                val f = LeanServer.safeChild(gd, "game.json")
                // the game's page and its Game Info show who made it (client/zz-app-texts.patch)
                if (credits == null || f == null || !f.isFile) child("game.json")
                else ApiResponse.json(200, JSONObject(f.readText()).put("credits", credits))
            }
            rest == listOf("inventory") -> child("inventory.json")
            rest.size == 3 && rest[0] == "level" -> child("level__${rest[1]}__${rest[2]}.json")
            rest.size == 3 && rest[0] == "doc" -> child("doc__${rest[1].lowercase()}__${rest[2]}.json")
            rest.size >= 2 && rest[0] == "images" -> {
                val f = LeanServer.safeChild(File(gd, "images"), rest.drop(1).joinToString("/"))
                    ?: return ApiResponse.error(404, "Not found")
                ApiResponse.file(f, mimeType(f.name))
            }
            else -> ApiResponse.error(404, "Not found")
        }
    }

    private fun leanRoute(method: String, p: List<String>, body: String?): ApiResponse {
        // /api/lean/start/:owner/:game
        if (method == "POST" && p.size == 3 && p[0] == "start") {
            val g = findGame(p[1], p[2]) ?: return ApiResponse.error(404, "Game not found")
            // returns at once; the process starts when the game's libraries are installed
            val i = lean.start(g)
            return ApiResponse.json(
                201,
                JSONObject().put("id", i.id).put("status", i.status).put("startedAt", LeanInstance.iso(i.startedAt)),
            )
        }
        // /api/lean/unblock/:owner/:game: the player retries after Lean was stopped repeatedly
        if (method == "POST" && p.size == 3 && p[0] == "unblock") {
            val g = findGame(p[1], p[2]) ?: return ApiResponse.error(404, "Game not found")
            lean.unblock(g)
            return ApiResponse(204, null)
        }
        if (p.firstOrNull() != "instances") return ApiResponse.error(404, "Not found")
        if (method == "GET" && p == listOf("instances", "count")) return ApiResponse.json(200, lean.countActive())
        if (p.size < 2) return ApiResponse.error(404, "Not found")
        val id = p[1]
        val action = p.getOrNull(2)
        return when {
            method == "GET" && action == null ->
                lean.get(id)?.let { ApiResponse.json(200, it.toJson()) } ?: ApiResponse.error(404, "Instance not found")
            (method == "DELETE" && action == null) || (method == "POST" && action == "stop") -> {
                if (!lean.stop(id)) return ApiResponse.error(404, "Instance not found")
                val i = lean.get(id)!!
                ApiResponse.json(200, JSONObject().put("id", i.id).put("status", i.status))
            }
            method == "POST" && action == "keepalive" ->
                if (lean.touch(id)) ApiResponse(204, null) else ApiResponse.error(404, "Instance not found")
            method == "POST" && action == "check" -> {
                val instance = lean.get(id) ?: return ApiResponse.error(404, "Instance not found")
                lean.touch(id)
                try {
                    ApiResponse.json(200, lean.check(instance, JSONObject(body ?: "{}")))
                } catch (e: ApiError) {
                    ApiResponse.error(e.status, e.message ?: "error")
                } catch (e: Exception) {
                    Log.w(TAG, "check failed", e)
                    // the client shows it after its own "Failed to check the proof"
                    ApiResponse.error(500, e.message ?: e.javaClass.simpleName)
                } finally {
                    lean.touch(id)
                }
            }
            // loads a level's imports ahead of time (not in lean4game's server; see LeanServer.prepare)
            method == "POST" && action == "prepare" -> {
                val instance = lean.get(id) ?: return ApiResponse.error(404, "Instance not found")
                lean.touch(id)
                val input = JSONObject(body ?: "{}")
                lean.prepare(instance, input.getString("world"), input.getInt("level"))
                ApiResponse(204, null)
            }
            else -> ApiResponse.error(404, "Not found")
        }
    }

    companion object {
        private const val TAG = "LeanApi"

        fun mimeType(name: String): String = when (name.substringAfterLast('.', "").lowercase()) {
            "html" -> "text/html"
            "js", "mjs" -> "text/javascript"
            "css" -> "text/css"
            "json", "map" -> "application/json"
            "webmanifest" -> "application/manifest+json"
            "svg" -> "image/svg+xml"
            "png" -> "image/png"
            "jpg", "jpeg" -> "image/jpeg"
            "gif" -> "image/gif"
            "webp" -> "image/webp"
            "ico" -> "image/x-icon"
            "woff" -> "font/woff"
            "woff2" -> "font/woff2"
            "ttf" -> "font/ttf"
            "otf" -> "font/otf"
            "txt", "md" -> "text/plain"
            "wasm" -> "application/wasm"
            else -> "application/octet-stream"
        }
    }
}
