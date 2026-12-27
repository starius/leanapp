// In the app, in place of the web edition's preparation for shared memory (web/runtime/isolation.mjs)
import { NativeWorker } from './native-worker.mjs'
import './page.mjs'
import { hidePreparing, showPreparing } from './preparing.mjs'

export async function isolate() {
  const ownProgress = location.pathname.startsWith('/console/')
  globalThis.leanOfflineCreateWorker = manifest => {
    const worker = new NativeWorker(manifest.bundles)
    if (!ownProgress) { worker.onprogress = showPreparing; worker.onend = hidePreparing }
    return worker
  }
  return true
}
