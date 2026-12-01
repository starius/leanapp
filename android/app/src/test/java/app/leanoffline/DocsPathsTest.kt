package app.leanoffline

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class DocsPathsTest {
    private val local = "https://appassets.androidplatform.net/mathlib4_docs"
    private val online = "https://leanprover-community.github.io/mathlib4_docs"

    @Test
    fun linksToTheOnlineDocumentationOpenInTheApp() {
        assertEquals("$local/find/?pattern=Finset.sum_insert#doc",
            DocsPaths.localUrl("$online/find/?pattern=Finset.sum_insert#doc"))
        assertEquals("$local/tactics.html#userName-rw", DocsPaths.localUrl("$online/tactics.html#userName-rw"))
        assertEquals("$local/Init/Prelude.html#Or.elim", DocsPaths.localUrl("$online/Init/Prelude.html#Or.elim"))
        assertEquals("$local/", DocsPaths.localUrl(online))
        assertEquals("$local/", DocsPaths.localUrl("$online/"))
        assertEquals("$local/#x", DocsPaths.localUrl("$online#x"))
    }

    @Test
    fun otherLinksDoNot() {
        for (u in listOf("http://leanprover-community.github.io/mathlib4_docs/x.html",
            "https://leanprover-community.github.io/mathlib4_docsx/a.html",
            "https://leanprover-community.github.io/mathematics_in_lean/",
            "https://leanprover-community.github.io.evil.example/mathlib4_docs/",
            "https://evil.example/https://leanprover-community.github.io/mathlib4_docs/",
            "https://github.com/leanprover-community/mathlib4")) {
            assertNull(u, DocsPaths.localUrl(u))
        }
        assertEquals("$online/Mathlib/Order/Basic.html#le_refl", DocsPaths.onlineUrl("$local/Mathlib/Order/Basic.html#le_refl"))
    }

    @Test
    fun requestsGetTheDocumentationsFilesOnly() {
        assertEquals("docs/index.html", DocsPaths.asset("/mathlib4_docs"))
        assertEquals("docs/index.html", DocsPaths.asset("/mathlib4_docs/"))
        assertEquals("docs/find/index.html", DocsPaths.asset("/mathlib4_docs/find/"))
        assertEquals("docs/Init/Prelude.html", DocsPaths.asset("/mathlib4_docs/Init/Prelude.html"))
        assertEquals("docs/declarations/declaration-data.bmp", DocsPaths.asset("/mathlib4_docs/declarations/declaration-data.bmp"))
        // as doc-gen4 writes it: SITE_ROOT + "/declarations/…"
        assertEquals("docs/declarations/declaration-data.bmp", DocsPaths.asset("/mathlib4_docs//declarations/declaration-data.bmp"))
        assertEquals("docs/x/index.html", DocsPaths.asset("/mathlib4_docs//x//"))
        for (p in listOf("/", "/index.html", "/g/hhu-adam/robo", "/mathlib4_docsx/a", "/mathlib4_docs/../client/index.html",
            "/mathlib4_docs/a/../../x", "/mathlib4_docs/./x", "/mathlib4_docs//../x", "/mathlib4_docs/a\\b",
            "/mathlib4_docs/a\u0000b")) {
            assertNull(p, DocsPaths.asset(p))
        }
        assertEquals("text/html", DocsPaths.mimeType("docs/index.html"))
        assertEquals("font/ttf", DocsPaths.mimeType("docs/fonts/JuliaMono-Regular.ttf"))
    }
}
