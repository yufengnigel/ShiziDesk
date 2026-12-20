import * as ort from './ort.wasm.min.mjs'
import { planar, regions, decode } from './pixels.mjs'

const engine = new URL('./', import.meta.url)
ort.env.wasm.numThreads = 1
ort.env.wasm.proxy = false
ort.env.wasm.wasmPaths = engine.href
ort.env.logLevel = 'error'
let detector, recognizer, active, alphabet
const path = (file) => new URL(file, engine).href
async function load(model) {
  const r = await fetch(path(model.file))
  if (!r.ok) throw Error('model')
  const buffer = await r.arrayBuffer()
  if (buffer.byteLength !== model.bytes) throw Error('length')
  if (globalThis.crypto?.subtle) {
    const bytes = new Uint8Array(await crypto.subtle.digest('SHA-256', buffer))
    if (Array.from(bytes, (x) => x.toString(16).padStart(2, '0')).join('') !== model.sha256)
      throw Error('checksum')
  }
  return ort.InferenceSession.create(new Uint8Array(buffer), { executionProviders: ['wasm'] })
}
async function run(session, ctx, w, h, stride = w) {
  const data = planar(ctx.getImageData(0, 0, w, h).data, w, h, stride)
  const input = new ort.Tensor('float32', data, [1, 3, h, stride])
  try {
    const outputs = await session.run({ [session.inputNames[0]]: input })
    return outputs[session.outputNames[0]]
  } finally {
    input.dispose()
  }
}
const ctx2d = (w, h) => new OffscreenCanvas(w, h).getContext('2d', { willReadFrequently: true })
async function detect(image) {
  const maxEdge = Math.max(image.width, image.height)
  const scale = Math.min(2, 1152 / maxEdge)
  const dim = (n) => Math.max(32, Math.round((n * scale) / 32) * 32)
  const w = dim(image.width),
    h = dim(image.height)
  const ctx = ctx2d(w, h)
  ctx.fillStyle = '#fff'
  ctx.fillRect(0, 0, w, h)
  ctx.drawImage(image, 0, 0, w, h)
  const output = await run(detector, ctx, w, h)
  const [, , oh, ow] = output.dims
  const boxes = regions(output.data, ow, oh, image.width / ow, image.height / oh)
  output.dispose()
  if (!boxes.length && image.width / image.height >= 1.3) {
    boxes.push({
      cx: image.width / 2,
      cy: image.height / 2,
      w: image.width,
      h: image.height,
      angle: 0,
      row: 0,
    })
  }
  return boxes
}
async function readBox(image, box) {
  const w = Math.min(1600, Math.max(8, Math.round((48 * box.w) / box.h)))
  const ctx = ctx2d(w, 48)
  ctx.fillStyle = '#fff'
  ctx.fillRect(0, 0, w, 48)
  ctx.translate(w / 2, 24)
  ctx.scale(w / box.w, 48 / box.h)
  ctx.rotate(-box.angle)
  ctx.drawImage(image, -box.cx, -box.cy)
  const output = await run(recognizer, ctx, w, 48, Math.max(320, Math.ceil(w / 8) * 8))
  if (output.dims.at(-1) !== alphabet.length) throw Error('alphabet')
  const result = decode(output.data, alphabet)
  output.dispose()
  return result
}
export async function recognize({ image, det, rec }, emit) {
  let stage = 'loading'
  try {
    if (!detector) detector = await load(det)
    if (active !== rec.file) {
      if (recognizer) await recognizer.release()
      active = null
      recognizer = null
      const [characters, session] = await Promise.all([
        fetch(path(rec.alphabet)).then((r) => r.json()),
        load(rec),
      ])
      alphabet = characters
      recognizer = session
      active = rec.file
    }
    stage = 'detecting'
    emit({ stage })
    const boxes = await detect(image)
    const lines = []
    const total = Math.min(240, boxes.length)
    for (let i = 0; i < total; i++) {
      const box = boxes[i]
      emit({ stage: 'reading', step: i + 1, total })
      if (typeof document !== 'undefined' && i % 3 === 0)
        await new Promise((resolve) => setTimeout(resolve, 0))
      const result = await readBox(image, box)
      if (result.score >= 0.48 && result.text) lines.push({ ...box, ...result })
    }
    emit({ stage: 'done', lines, limited: boxes.length > total })
  } catch (error) {
    console.error('OCR ' + stage, String(error))
    emit({ stage: stage === 'loading' ? 'loadError' : 'readError' })
  } finally {
    image.close()
  }
}
if (typeof document === 'undefined')
  self.onmessage = (event) => recognize(event.data, (m) => self.postMessage(m))
