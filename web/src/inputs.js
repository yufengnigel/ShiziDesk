export const android = location.hostname === 'appassets.androidplatform.net' ? window.ShiziAndroid : null
export const extension = location.protocol === 'chrome-extension:'
export const repo = 'https://github.com/yufengnigel/ShiziDesk'
const asset = (file) => new URL(file, document.baseURI)
export const engineURL = asset('engine/worker.mjs')
export const isImage = (blob) =>
  blob &&
  /^image\/(jpeg|png|webp|gif|bmp|avif|heic|heif|x-png|pjpeg)$/i.test(blob.type) &&
  blob.size > 0 &&
  blob.size <= 20000000

export async function prepare(blob, rotate = false) {
  if (!rotate && !isImage(blob)) throw Error('badFile')
  const bmp = await createImageBitmap(blob, { imageOrientation: 'from-image' })
  try {
    const scale = Math.min(1, 2680 / Math.max(bmp.width, bmp.height))
    const w = Math.max(1, Math.round(bmp.width * scale)),
      h = Math.max(1, Math.round(bmp.height * scale))
    const canvas = document.createElement('canvas')
    canvas.width = rotate ? h : w
    canvas.height = rotate ? w : h
    const ctx = canvas.getContext('2d')
    ctx.fillStyle = '#fff'
    ctx.fillRect(0, 0, canvas.width, canvas.height)
    if (rotate) {
      ctx.translate(h, 0)
      ctx.rotate(Math.PI / 2)
    }
    ctx.drawImage(bmp, 0, 0, w, h)
    const file = await new Promise((resolve) => canvas.toBlob(resolve, 'image/png'))
    if (!file) throw Error('badFile')
    return { file, width: canvas.width, height: canvas.height }
  } finally {
    bmp.close()
  }
}

export async function fromClipboard() {
  for (const item of await navigator.clipboard.read()) {
    const type = item.types.find((t) => t.startsWith('image/'))
    if (type) return item.getType(type)
  }
  throw Error('noPaste')
}
export async function captured() {
  const job = location.hash.slice(1)
  if (!job || !extension) return null
  history.replaceState(null, '', location.pathname)
  const result = await chrome.runtime.sendMessage({ job })
  if (!result?.data?.startsWith('data:image/png;base64,')) throw Error('captureError')
  const bytes = Uint8Array.from(atob(result.data.split(',')[1]), (c) => c.charCodeAt(0))
  return new Blob([bytes], { type: 'image/png' })
}

export async function save(text) {
  if (android) {
    android.save(text)
    return
  }
  const link = document.createElement('a')
  link.href = URL.createObjectURL(new Blob(['\uFEFF', text], { type: 'text/plain;charset=utf-8' }))
  link.download = 'GlyphSkiff.txt'
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 30000)
}
export let offlineReady = Promise.resolve()
export function boot(onBlob, onError) {
  if (android) {
    window.shiziImage = async (name) => {
      try {
        const response = await fetch(asset('incoming/' + name), { cache: 'no-store' })
        if (!response.ok) throw Error()
        onBlob(await response.blob())
      } catch {
        onError('badFile')
      }
    }
    window.shiziFailure = () => onError('failed')
    android.ready()
  } else if (extension) {
    captured()
      .then((file) => file && onBlob(file))
      .catch(() => onError('captureError'))
  } else if ('serviceWorker' in navigator && window.isSecureContext) {
    offlineReady = Promise.race([
      navigator.serviceWorker
        .register('./sw.js')
        .then(() => navigator.serviceWorker.ready)
        .catch(() => {}),
      new Promise((done) => setTimeout(done, 3500)),
    ])
  }
}
