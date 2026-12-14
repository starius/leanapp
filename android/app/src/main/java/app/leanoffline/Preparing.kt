package app.leanoffline

import android.app.Activity
import android.graphics.Color
import android.os.Handler
import android.os.Looper
import android.text.format.Formatter
import android.util.Log
import android.view.Gravity
import android.view.View
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ProgressBar
import android.widget.TextView

/**
 * Waits for [ContentStore.prepare] (recovery, then the first-launch install), which every
 * activity of the process shares: a recreated activity, or one that Android restores without
 * the others, attaches to the running work instead of starting its own. The progress screen
 * appears when there is something to install, or when preparing takes longer than a moment
 * (e.g. deleting the previous version's files after an update), so that the screen is never
 * blank for long; a failure shows why, with Retry. Then runs [onReady] on the main thread,
 * unless the activity is gone.
 */
fun Activity.prepareContent(content: ContentStore, onReady: () -> Unit) {
    val main = Handler(Looper.getMainLooper())
    fun onMain(block: () -> Unit) = main.post { if (!isDestroyed) block() }
    val pad = (24 * resources.displayMetrics.density).toInt()
    val title = TextView(this).apply { textSize = 20f; text = getString(R.string.preparing_title) }
    val detail = TextView(this).apply { textSize = 14f; text = getString(R.string.preparing_detail); setPadding(0, pad / 2, 0, pad) }
    val bar = ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal).apply { max = 1000 }
    val status = TextView(this).apply { textSize = 13f; setPadding(0, pad / 3, 0, 0) }
    val retry = Button(this).apply { text = getString(R.string.retry); visibility = View.GONE }
    val layout = LinearLayout(this).apply {
        orientation = LinearLayout.VERTICAL
        gravity = Gravity.CENTER_VERTICAL
        setPadding(pad, pad, pad, pad)
        setBackgroundColor(Color.WHITE)
        addView(title); addView(detail); addView(bar); addView(status); addView(retry)
    }
    var shown = false
    var ready = false
    fun show() {
        if (!shown) { setContentView(edgeToEdge(layout)); shown = true }
    }
    content.removingListener = {
        onMain {
            show()
            if (bar.isIndeterminate) status.text = getString(R.string.preparing_removing)
        }
    }
    content.progressListener = { done, total ->
        onMain {
            show()
            bar.isIndeterminate = false
            bar.progress = if (total > 0) (done * 1000 / total).toInt() else 0
            status.text = getString(
                R.string.progress_of,
                Formatter.formatShortFileSize(this, done),
                Formatter.formatShortFileSize(this, total),
            )
        }
    }

    fun run() {
        retry.visibility = View.GONE
        bar.isIndeterminate = true
        status.text = ""
        // usually ready at once; if not, the screen says what is going on
        main.postDelayed({
            if (!isDestroyed && !ready) {
                show()
                if (content.removing && bar.isIndeterminate) status.text = getString(R.string.preparing_removing)
            }
        }, 300)
        content.prepare().whenComplete { _, err ->
            val e = if (err is java.util.concurrent.CompletionException) err.cause ?: err else err
            onMain {
                if (e == null) {
                    ready = true
                    content.progressListener = null
                    content.removingListener = null
                    onReady()
                    return@onMain
                }
                Log.e("LeanOffline", "content install failed", e)
                show()
                bar.isIndeterminate = false
                status.text = if (e is NotEnoughStorage) getString(
                    R.string.error_storage,
                    Formatter.formatShortFileSize(this, e.needed),
                    Formatter.formatShortFileSize(this, e.available),
                ) else getString(R.string.error_prepare, e.message ?: e.javaClass.simpleName)
                retry.visibility = View.VISIBLE
            }
        }
    }
    retry.setOnClickListener { run() }
    run()
}
