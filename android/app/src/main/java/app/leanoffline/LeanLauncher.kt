package app.leanoffline

import android.content.Context
import android.util.Log
import org.json.JSONObject
import java.io.File
import java.io.FileWriter
import java.io.IOException

/** Starts Lean's language server (`lean --server`) as the app runs it, for the games and the console. */
class LeanLauncher(
    private val leanExe: File,
    private val nativeLibDir: File,
    private val homeDir: File,
    private val tmpDir: File,
    private val logDir: File,
    /** a TZif file; Android has no /etc/localtime, which Lean reads otherwise */
    private val tzFile: File?,
) {
    /**
     * Lean's language server in [dir] (the root of its documents' module names, as Lake would
     * derive them) with the libraries of [leanPath] and the Lean [options] Lake would pass. With
     * [worker], the file worker of that document alone, as the server starts it (`--worker`).
     */
    fun start(dir: File, leanPath: List<File>, options: JSONObject = JSONObject(), worker: String? = null): Process {
        val args = mutableListOf(leanExe.path, if (worker == null) "--server" else "--worker")
        for (k in options.keys()) args += "-D$k=${options.get(k)}"
        if (worker != null) args += worker
        val pb = ProcessBuilder(args).directory(dir)
        val env = pb.environment()
        env.remove("LEAN_SYSROOT")
        env.remove("LAKE")
        env["LEAN_PATH"] = leanPath.joinToString(":") { it.path }
        env["LEAN_SRC_PATH"] = dir.path
        env["LEAN_WORKER_PATH"] = leanExe.path
        env["LD_LIBRARY_PATH"] = nativeLibDir.path
        env["HOME"] = homeDir.path
        env["TMPDIR"] = tmpDir.path
        if (tzFile != null) env["TZ"] = ":" + tzFile.path
        tmpDir.mkdirs()
        return pb.start()
    }

    /** Copies the process's stderr to logcat and to `NAME.log` (the last few logs are kept) */
    fun logStderr(name: String, process: Process) {
        logDir.mkdirs()
        logDir.listFiles()?.sortedBy { it.lastModified() }?.dropLast(5)?.forEach { it.delete() }
        val log = File(logDir, "$name.log")
        Thread({
            try {
                FileWriter(log).use { w ->
                    process.errorStream.bufferedReader().forEachLine { line ->
                        Log.w(TAG, "[lean] $line")
                        w.write(line); w.write("\n"); w.flush()
                    }
                }
            } catch (_: IOException) {}
        }, "lean-stderr").apply { isDaemon = true }.start()
    }

    companion object {
        private const val TAG = "LeanServer"

        /** Lean of the APK, with the app's folders */
        fun forApp(context: Context): LeanLauncher {
            val nativeDir = File(context.applicationInfo.nativeLibraryDir)
            return LeanLauncher(
                leanExe = File(nativeDir, "liblean.so"),
                nativeLibDir = nativeDir,
                homeDir = context.filesDir,
                tmpDir = File(context.cacheDir, "tmp"),
                logDir = File(context.filesDir, "logs"),
                tzFile = installAsset(context, "tz/UTC", File(context.filesDir, "tz/UTC")),
            )
        }

        private fun installAsset(context: Context, name: String, dest: File): File? = try {
            if (!dest.exists()) {
                dest.parentFile?.mkdirs()
                context.assets.open(name).use { input -> dest.outputStream().use { input.copyTo(it) } }
            }
            dest
        } catch (e: IOException) {
            Log.w(TAG, "could not install $name", e)
            null
        }
    }
}
