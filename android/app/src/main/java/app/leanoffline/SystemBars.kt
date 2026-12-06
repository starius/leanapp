package app.leanoffline

import android.app.Activity
import android.graphics.Color
import android.os.Build
import android.view.View
import android.view.ViewGroup
import android.view.WindowInsets
import android.view.WindowInsetsController
import android.widget.LinearLayout

/** the lean4game client's `--color-primary`, behind the status bar */
val BAR_COLOR = Color.rgb(0x10, 0x70, 0xb0)

/**
 * Apps targeting Android 15+ are always drawn edge to edge, behind the status and
 * navigation bars. Draw edge to edge on every version and keep the content clear of
 * the bars, display cutouts and the keyboard ourselves.
 */
@Suppress("DEPRECATION")
fun Activity.setupSystemBars(dark: Boolean = false) {
    window.decorView // creates the decor; the insets controller needs it
    window.statusBarColor = Color.TRANSPARENT
    window.navigationBarColor = Color.TRANSPARENT
    if (Build.VERSION.SDK_INT >= 30) {
        window.setDecorFitsSystemWindows(false)
        // white status bar icons on the blue strip, dark navigation icons on white (light ones when dark)
        window.insetsController?.setSystemBarsAppearance(
            if (dark) 0 else WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS,
            WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS or WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS,
        )
    } else {
        window.decorView.systemUiVisibility = View.SYSTEM_UI_FLAG_LAYOUT_STABLE or
            View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN or View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION or
            (if (dark) 0 else View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR)
    }
}

/**
 * [content] between a strip under the status bar and one under the navigation bar or keyboard
 * (of [background], the content's background).
 */
@Suppress("DEPRECATION")
fun Activity.edgeToEdge(content: View, background: Int = Color.WHITE): View {
    val top = View(this).apply { setBackgroundColor(BAR_COLOR) }
    val bottom = View(this).apply { setBackgroundColor(background) }
    val root = LinearLayout(this).apply {
        orientation = LinearLayout.VERTICAL
        setBackgroundColor(background)
        addView(top, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0))
        addView(content, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f))
        addView(bottom, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0))
    }
    root.setOnApplyWindowInsetsListener { v, insets ->
        val l: Int; val t: Int; val r: Int; val b: Int
        if (Build.VERSION.SDK_INT >= 30) {
            val i = insets.getInsets(
                WindowInsets.Type.systemBars() or WindowInsets.Type.displayCutout() or WindowInsets.Type.ime(),
            )
            l = i.left; t = i.top; r = i.right; b = i.bottom
        } else {
            l = insets.systemWindowInsetLeft; t = insets.systemWindowInsetTop
            r = insets.systemWindowInsetRight; b = insets.systemWindowInsetBottom
        }
        v.setPadding(l, 0, r, 0)
        if (top.layoutParams.height != t || bottom.layoutParams.height != b) {
            top.layoutParams = top.layoutParams.apply { height = t }
            bottom.layoutParams = bottom.layoutParams.apply { height = b }
        }
        if (Build.VERSION.SDK_INT >= 30) WindowInsets.CONSUMED else insets.consumeSystemWindowInsets()
    }
    return root
}
