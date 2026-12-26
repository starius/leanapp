package app.leanoffline

import android.app.Activity
import android.os.Build
import android.util.Log
import android.webkit.WebView
import android.window.OnBackInvokedDispatcher

/**
 * The phone's Back button or gesture runs [handler] and nothing else: it goes one level up in the
 * app and never ends it. Android 13 and later call it (enableOnBackInvokedCallback in the
 * manifest); before that the screen's onBackPressed does.
 */
fun Activity.onBack(handler: () -> Unit) {
    if (Build.VERSION.SDK_INT >= 33) {
        onBackInvokedDispatcher.registerOnBackInvokedCallback(OnBackInvokedDispatcher.PRIORITY_DEFAULT) { handler() }
    }
}

/**
 * Back in the page, which knows its levels: its `leanOfflineBack` closes what is open or goes one
 * level up, and says whether it did. [otherwise] runs if it did not, or if the page gives no answer.
 */
fun WebView.pageBack(otherwise: () -> Unit) {
    var answered = false
    fun answer(handled: Boolean) {
        if (answered) return
        answered = true
        if (!handled) otherwise()
    }
    val late = Runnable {
        Log.w("LeanOfflineBack", "no answer from the page")
        answer(false)
    }
    postDelayed(late, BACK_TIMEOUT_MS)
    evaluateJavascript("(() => { try { return !!window.leanOfflineBack?.() } catch (e) { console.error('Back failed', e); return false } })()") {
        removeCallbacks(late)
        answer(it == "true")
    }
}

private const val BACK_TIMEOUT_MS = 3000L
