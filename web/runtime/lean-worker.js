// Classic worker: Emscripten's generated lean.js is loaded with importScripts.
// Recent Emscripten versions start pthreads from the outer worker's URL.
if (self.name.startsWith('em-pthread')) {
  importScripts(new URL('../engine/lean.js', self.location.href).href)
} else self.onmessage = async ({ data }) => {
  if (data.type !== 'start') return
  self.onmessage = null
  self.addEventListener('unhandledrejection', event => {
    self.postMessage({ type: 'error', error: String(event.reason?.stack || event.reason) })
    event.preventDefault()
  })
  try {
    const { base, game, uri, packs } = data
    self.Module = {
      noInitialRun: true,
      thisProgram: '/content/bin/lean',
      mainScriptUrlOrBlob: new URL('engine/lean.js', base).href,
      locateFile: name => new URL(`engine/${name}`, base).href,
      print: text => self.postMessage({ type: 'log', text }),
      printErr: text => self.postMessage({ type: 'log', text }),
      onExit: code => self.postMessage({ type: 'error', error: `Lean exited (code ${code})` }),
      onAbort: reason => self.postMessage({ type: 'error', error: String(reason) }),
      preRun: [function () {
        Module.addRunDependency('content')
        install().then(() => Module.removeRunDependency('content')).catch(fail)
      }],
      onRuntimeInitialized() {
        self.postMessage({ type: 'ready', buffer: Module.HEAPU8.buffer,
          rings: [0, 1, 2].map(n => Number(Module._lean_web_ring(n))) })
        const options = Object.entries(game.options || {}).map(([k, v]) => `-D${k}=${v}`)
        try { Module.callMain(['--worker', '-j2', ...options, uri]) }
        catch (error) { fail(error) }
      },
    }
    function fail(error) { self.postMessage({ type: 'error', error: String(error?.stack || error) }) }
    async function install() {
      const FS = Module.FS
      const decoder = new TextDecoder()
      let count = 0
      for (const pack of packs) {
        const response = await fetch(new URL(pack, base))
        if (!response.ok) throw new Error(`Missing library pack: ${pack}`)
        const buffer = await new Response(response.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
        const view = new DataView(buffer)
        let offset = 0
        while (offset < buffer.byteLength) {
          const pathSize = view.getUint32(offset, true)
          const size = view.getUint32(offset + 4, true)
          offset += 8
          const path = '/content/' + decoder.decode(new Uint8Array(buffer, offset, pathSize))
          offset += pathSize
          FS.mkdirTree(path.slice(0, path.lastIndexOf('/')))
          FS.writeFile(path, new Uint8Array(buffer, offset, size))
          offset += size
        }
        self.postMessage({ type: 'progress', done: ++count, total: packs.length })
      }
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
    importScripts(new URL('engine/lean.js', base).href)
  } catch (error) {
    self.postMessage({ type: 'error', error: String(error?.stack || error) })
  }
}
