// Classic worker: Emscripten's generated lean.js is loaded with importScripts.
// Its pthreads start from Module.mainScriptUrlOrBlob, the versioned lean.js itself.
self.onmessage = async ({ data }) => {
  if (data.type !== 'start') return
  const children = []
  let stopping = false
  function childWorker(...args) {
    if (stopping) throw new Error('Lean worker stopped')
    const child = new Worker(...args)
    children.push(child)
    return child
  }
  self.onmessage = ({ data }) => {
    if (data.type !== 'stop' || stopping) return
    stopping = true
    // The Emscripten pool can be only partly initialized on cancellation.
    // Always release the transport and library workers as well.
    try { if (typeof PThread !== 'undefined') PThread.terminateAllThreads() } catch {}
    for (const child of children) {
      try { child.terminate() } catch {}
    }
    children.length = 0
    try { self.postMessage({ type: 'stopped' }) }
    finally { self.close() }
  }
  self.addEventListener('unhandledrejection', event => {
    self.postMessage({ type: 'error', error: String(event.reason?.stack || event.reason) })
    event.preventDefault()
  })
  try {
    const { base, game, uri, packs, libraryIndex, enginePath } = data
    self.Module = {
      noInitialRun: true,
      thisProgram: '/content/bin/lean',
      mainScriptUrlOrBlob: new URL(enginePath + 'lean.js', base).href,
      locateFile: name => new URL(enginePath + name, base).href,
      print: text => self.postMessage({ type: 'log', text }),
      printErr: text => self.postMessage({ type: 'log', text }),
      onExit: code => self.postMessage({ type: 'error', error: `Lean exited (code ${code})` }),
      onAbort: reason => self.postMessage({ type: 'error', error: String(reason) }),
      preRun: [function () {
        Module.addRunDependency('content')
        install().then(() => { if (!stopping) Module.removeRunDependency('content') }).catch(fail)
      }],
      onRuntimeInitialized() {
        if (stopping) return
        const channel = new MessageChannel()
        const transport = childWorker(new URL('runtime/transport-worker.mjs', base), { type: 'module' })
        transport.onerror = event => fail(new Error(event.message))
        transport.onmessage = ({ data }) => {
          if (stopping || data.type !== 'ready') return
          self.postMessage({ type: 'ready', port: channel.port1 }, [channel.port1])
          const options = Object.entries(game.options || {}).map(([k, v]) => `-D${k}=${v}`)
          try { Module.callMain(['--worker', '-j2', ...options, uri]) }
          catch (error) { fail(error) }
        }
        transport.postMessage({ buffer: Module.HEAPU8.buffer,
          rings: [0, 1, 2].map(n => Number(Module._lean_web_ring(n))), port: channel.port2 }, [channel.port2])
      },
    }
    function fail(error) { if (!stopping) self.postMessage({ type: 'error', error: String(error?.stack || error) }) }
    async function install() {
      const FS = Module.FS
      importScripts(new URL('runtime/library-fs.js', base).href)
      await leanInstallLibraries(FS, base, packs, libraryIndex, childWorker)
      const core = game.leanPath.find(path => path.includes('/core@'))
      if (core) {
        FS.mkdirTree('/content/lib')
        FS.symlink('/content/' + core, '/content/lib/lean')
      }
      FS.mkdirTree('/content/bin')
      FS.mkdirTree('/tmp')
      FS.mkdirTree('/content/' + game.dir)
      FS.chdir('/content/' + game.dir)
      Module.ENV = Module.ENV || {}
      // ENV is exported by the matching engine build.
      Module.ENV.LEAN_PATH = game.leanPath.map(p => '/content/' + p).join(':')
      Module.ENV.LEAN_SYSROOT = '/content'
      Module.ENV.LEAN_SRC_PATH = '/content/' + game.dir
    }
    importScripts(new URL(enginePath + 'lean.js', base).href)
  } catch (error) {
    self.postMessage({ type: 'error', error: String(error?.stack || error) })
  }
}
