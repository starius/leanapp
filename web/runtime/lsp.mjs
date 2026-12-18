const encoder = new TextEncoder()
const decoder = new TextDecoder()
export function frame(message) {
  const body = encoder.encode(JSON.stringify(message))
  const header = encoder.encode(`Content-Length: ${body.length}\r\n\r\n`)
  const result = new Uint8Array(header.length + body.length)
  result.set(header); result.set(body, header.length)
  return result
}
export class Parser {
  bytes = new Uint8Array()
  constructor(receive) { this.receive = receive }
  push(chunk) {
    if (!chunk.length) return
    const combined = new Uint8Array(this.bytes.length + chunk.length)
    combined.set(this.bytes); combined.set(chunk, this.bytes.length)
    this.bytes = combined
    while (this.bytes.length) {
      let end = -1
      for (let i = 0; i + 3 < this.bytes.length; i++) {
        if (this.bytes[i] === 13 && this.bytes[i + 1] === 10 && this.bytes[i + 2] === 13 && this.bytes[i + 3] === 10) { end = i; break }
      }
      if (end < 0) return
      const match = /^Content-Length:\s*(\d+)$/im.exec(decoder.decode(this.bytes.subarray(0, end)))
      if (!match) throw new Error('Invalid Lean protocol header')
      const length = Number(match[1])
      if (length > 64 * 1024 * 1024) throw new Error('Lean response exceeds 64 MiB')
      if (this.bytes.length < end + 4 + length) return
      const message = JSON.parse(decoder.decode(this.bytes.subarray(end + 4, end + 4 + length)))
      this.bytes = this.bytes.slice(end + 4 + length)
      this.receive(message)
    }
  }
}
export class Lsp {
  pending = new Map()
  nextId = 1
  constructor(send, notification = () => {}) {
    this.send = send
    this.notification = notification
    this.parser = new Parser(message => {
      if (message.id !== undefined && !message.method) {
        const pending = this.pending.get(message.id)
        if (!pending) return
        this.pending.delete(message.id)
        clearTimeout(pending.timer)
        if (message.error) pending.reject(new Error(message.error.message))
        else pending.resolve(message.result)
      } else if (message.method && message.id !== undefined) {
        this.send(frame({ jsonrpc: '2.0', id: message.id, result: null }))
      } else if (message.method) this.notification(message.method, message.params)
    })
  }
  notify(method, params) { this.send(frame({ jsonrpc: '2.0', method, params })) }
  request(method, params, timeout = 600000) {
    const id = this.nextId++
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        this.pending.delete(id)
        reject(new Error(`Lean timed out: ${method}`))
      }, timeout)
      this.pending.set(id, { resolve, reject, timer })
      try { this.send(frame({ jsonrpc: '2.0', id, method, params })) }
      catch (error) { clearTimeout(timer); this.pending.delete(id); reject(error) }
    })
  }
  close(error = new Error('Lean stopped')) {
    for (const p of this.pending.values()) { clearTimeout(p.timer); p.reject(error) }
    this.pending.clear()
  }
}
