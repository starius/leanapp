// Shared single-producer/single-consumer byte queue. Matches engine/web-stdio.h.
export const CAPACITY = 1024 * 1024
export class Ring {
  constructor(buffer, offset) {
    this.control = new Int32Array(buffer, Number(offset), 4)
    this.bytes = new Uint8Array(buffer, Number(offset) + 16, CAPACITY)
  }
  write(bytes) {
    const [read, write] = [Atomics.load(this.control, 0) >>> 0, Atomics.load(this.control, 1) >>> 0]
    if (bytes.length > CAPACITY - ((write - read) >>> 0)) return false
    for (let i = 0; i < bytes.length; i++) this.bytes[(write + i) % CAPACITY] = bytes[i]
    Atomics.store(this.control, 1, (write + bytes.length) | 0)
    Atomics.add(this.control, 2, 1)
    Atomics.notify(this.control, 2)
    return true
  }
  read() {
    const read = Atomics.load(this.control, 0) >>> 0
    const write = Atomics.load(this.control, 1) >>> 0
    const result = new Uint8Array((write - read) >>> 0)
    for (let i = 0; i < result.length; i++) result[i] = this.bytes[(read + i) % CAPACITY]
    Atomics.store(this.control, 0, write | 0)
    Atomics.add(this.control, 2, 1)
    Atomics.notify(this.control, 2)
    return result
  }
}
