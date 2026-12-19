import { Ring } from './ring.mjs'

// Keep the large shared Wasm buffer out of the page's heap. Terminating the Lean
// owner also terminates this child, releasing its buffer without waiting for page GC.
self.onmessage = ({ data: { buffer, rings, port } }) => {
  const input = new Ring(buffer, rings[0])
  const output = new Ring(buffer, rings[1])
  const stderr = new Ring(buffer, rings[2])
  const queue = []
  port.onmessage = ({ data }) => queue.push(data)
  setInterval(() => {
    try {
      while (queue.length) {
        const bytes = queue[0], chunk = bytes.subarray(0, 65536)
        if (!input.write(chunk)) break
        if (chunk.length === bytes.length) queue.shift()
        else queue[0] = bytes.subarray(chunk.length)
      }
      for (const [type, ring] of [['stdout', output], ['stderr', stderr]]) {
        const bytes = ring.read()
        if (bytes.length) port.postMessage({ type, bytes }, [bytes.buffer])
      }
    } catch (error) { port.postMessage({ type: 'error', error: String(error?.stack || error) }) }
  }, 20)
  self.postMessage({ type: 'ready' })
}
