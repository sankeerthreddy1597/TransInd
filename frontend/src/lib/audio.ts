export function float32ToPcm16(buffer: Float32Array): ArrayBuffer {
  const output = new ArrayBuffer(buffer.length * 2)
  const view = new DataView(output)
  for (let i = 0; i < buffer.length; i++) {
    const clamped = Math.max(-1, Math.min(1, buffer[i]))
    view.setInt16(i * 2, clamped * 0x7fff, true)
  }
  return output
}

export function arrayBufferToBase64(buf: ArrayBuffer): string {
  const bytes = new Uint8Array(buf)
  let binary = ''
  for (let i = 0; i < bytes.byteLength; i++) {
    binary += String.fromCharCode(bytes[i])
  }
  return btoa(binary)
}
