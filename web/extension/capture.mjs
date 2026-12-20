// These two functions run in the isolated world of the active tab.
export function choose(hint) {
  return new Promise((resolve) => {
    globalThis.__shiziCancel?.()
    const host = document.createElement('div')
    host.style.cssText =
      'all:initial!important;position:fixed!important;inset:0!important;z-index:2147483647!important;cursor:crosshair!important;touch-action:none!important;display:block!important;user-select:none!important'
    const root = host.attachShadow({ mode: 'closed' })
    const mask = document.createElement('div'),
      label = document.createElement('div')
    mask.style.cssText =
      'position:absolute;box-sizing:border-box;box-shadow:0 0 0 200vmax #10162f66;pointer-events:none'
    label.style.cssText =
      'position:absolute;top:24px;left:50%;transform:translateX(-50%);background:#211f3f;color:white;padding:10px 18px;border-radius:10px;white-space:nowrap;font:500 14px system-ui;pointer-events:none'
    label.textContent = hint
    root.append(mask, label)
    document.documentElement.append(host)
    const events = new AbortController()
    let start, rect
    function finish(value) {
      if (events.signal.aborted) return
      events.abort()
      host.remove()
      delete globalThis.__shiziCancel
      if (!value) return resolve(null)
      requestAnimationFrame(() => requestAnimationFrame(() => resolve(value)))
    }
    const cancel = () => finish(null)
    globalThis.__shiziCancel = cancel
    const listen = (el, type, fn) =>
      el.addEventListener(type, fn, { capture: true, signal: events.signal, passive: false })
    const clamp = (n, limit) => Math.max(0, Math.min(n, limit))
    function move(e) {
      if (!start) return
      const x = clamp(e.clientX, innerWidth),
        y = clamp(e.clientY, innerHeight)
      rect = {
        x: Math.min(start.x, x),
        y: Math.min(start.y, y),
        w: Math.abs(start.x - x),
        h: Math.abs(start.y - y),
        vw: innerWidth,
        vh: innerHeight,
      }
      Object.assign(mask.style, {
        left: rect.x + 'px',
        top: rect.y + 'px',
        width: rect.w + 'px',
        height: rect.h + 'px',
        border: '2px solid #8475ff',
      })
    }
    listen(host, 'pointerdown', (e) => {
      e.preventDefault()
      if (e.button !== 0) return cancel()
      start = { x: e.clientX, y: e.clientY }
      label.hidden = true
      host.setPointerCapture(e.pointerId)
    })
    listen(host, 'pointermove', move)
    listen(host, 'pointerup', (e) => {
      move(e)
      finish(rect?.w >= 5 && rect?.h >= 5 ? rect : null)
    })
    listen(host, 'wheel', (e) => e.preventDefault())
    listen(host, 'contextmenu', (e) => {
      e.preventDefault()
      cancel()
    })
    listen(host, 'pointercancel', cancel)
    listen(window, 'resize', cancel)
    listen(window, 'blur', cancel)
    listen(window, 'keydown', (e) => {
      if (e.key === 'Escape') {
        e.preventDefault()
        e.stopImmediatePropagation()
        cancel()
      }
    })
  })
}
export function fromImage(url) {
  const list = Array.from(document.images).filter((i) => i.currentSrc === url || i.src === url)
  const img = list.find((i) => i.matches(':hover')) || (list.length === 1 && list[0])
  if (!img || !img.naturalWidth) return null
  try {
    const canvas = document.createElement('canvas')
    const scale = Math.min(1, 2400 / Math.max(img.naturalWidth, img.naturalHeight))
    canvas.width = Math.round(img.naturalWidth * scale)
    canvas.height = Math.round(img.naturalHeight * scale)
    canvas.getContext('2d').drawImage(img, 0, 0, canvas.width, canvas.height)
    return { data: canvas.toDataURL('image/png') }
  } catch {
    // A cross-origin image may be visible but not readable through canvas.
    const r = img.getBoundingClientRect()
    if (
      r.width < 5 ||
      r.height < 5 ||
      r.left < 0 ||
      r.top < 0 ||
      r.right > innerWidth ||
      r.bottom > innerHeight
    )
      return null
    return { x: r.x, y: r.y, w: r.width, h: r.height, vw: innerWidth, vh: innerHeight }
  }
}
export async function crop(frame, { x, y, w, h, vw, vh }) {
  const bytes = Uint8Array.from(atob(frame.split(',')[1]), (c) => c.charCodeAt(0))
  const img = await createImageBitmap(new Blob([bytes], { type: 'image/png' }))
  const sx = img.width / vw,
    sy = img.height / vh
  const canvas = new OffscreenCanvas(Math.max(1, Math.round(w * sx)), Math.max(1, Math.round(h * sy)))
  canvas
    .getContext('2d')
    .drawImage(img, x * sx, y * sy, w * sx, h * sy, 0, 0, canvas.width, canvas.height)
  img.close()
  const blob = await canvas.convertToBlob({ type: 'image/png' })
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onerror = () => reject(reader.error)
    reader.onload = () => resolve(reader.result)
    reader.readAsDataURL(blob)
  })
}
