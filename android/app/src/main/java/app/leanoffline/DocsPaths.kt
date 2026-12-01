package app.leanoffline

/**
 * The URLs of the offline Mathlib documentation (see [DocsActivity]): the online documentation
 * https://leanprover-community.github.io/mathlib4_docs/ is at
 * https://appassets.androidplatform.net/mathlib4_docs/ in the app, served from the assets
 * `docs/`.
 */
object DocsPaths {
    const val ONLINE = "https://leanprover-community.github.io/mathlib4_docs"
    const val LOCAL = "https://${MainActivity.HOST}/mathlib4_docs"
    private const val ASSETS = "docs/"

    /** The app's URL for a link into the online documentation, or null for any other URL. */
    fun localUrl(url: String): String? = rebase(url, ONLINE, LOCAL)

    /** The online URL of a page of the app's documentation, or null for any other URL. */
    fun onlineUrl(url: String): String? = rebase(url, LOCAL, ONLINE)

    /** URL with the prefix FROM replaced by TO; the prefix must end at a path segment. */
    private fun rebase(url: String, from: String, to: String): String? {
        if (!url.startsWith(from)) return null
        val rest = url.substring(from.length)
        if (rest.isNotEmpty() && rest[0] !in "/?#") return null
        return to + (if (rest.isEmpty() || rest[0] != '/') "/$rest" else rest)
    }

    /**
     * The asset of the app's documentation at the (decoded) path PATH of a request, e.g.
     * `/mathlib4_docs/Init/Prelude.html` -> `docs/Init/Prelude.html`, `/mathlib4_docs/find/` ->
     * `docs/find/index.html`; null if PATH is not inside the documentation or not a plain
     * relative path. Repeated slashes count as one, as on a web server: doc-gen4 writes
     * `SITE_ROOT + "/declarations/…"`, with a SITE_ROOT that ends in a slash.
     */
    fun asset(path: String): String? {
        val prefix = "/mathlib4_docs"
        if (path != prefix && !path.startsWith("$prefix/")) return null
        val parts = path.removePrefix(prefix).split("/").filter { it.isNotEmpty() }
        if (parts.any { it == "." || it == ".." || it.any { c -> c == '\\' || c < ' ' } }) return null
        val dir = path.endsWith("/") || parts.isEmpty()
        return ASSETS + (parts + if (dir) listOf("index.html") else emptyList()).joinToString("/")
    }

    /** Whether ASSET is a page (rather than a script, style, font or data). */
    fun isPage(asset: String) = asset.endsWith(".html")

    fun mimeType(asset: String): String = when (asset.substringAfterLast('.', "").lowercase()) {
        "html" -> "text/html"
        "css" -> "text/css"
        "js", "mjs" -> "text/javascript"
        "json" -> "application/json"
        "svg" -> "image/svg+xml"
        "bmp" -> "image/bmp" // doc-gen4's search index (JSON) has this name
        "woff2" -> "font/woff2"
        "woff" -> "font/woff"
        "ttf" -> "font/ttf"
        "otf" -> "font/otf"
        "txt" -> "text/plain"
        else -> "application/octet-stream"
    }
}
