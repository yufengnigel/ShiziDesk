// PP-OCR consumes planar BGR pixels in [-1, 1]. The unused strip in a recognition
// tensor is zero padding, distinct from the white background of a transparent image.
export function planar(rgba, w, h, stride = w) {
  const plane = stride * h
  const out = new Float32Array(3 * plane)
  for (let y = 0, i = 0; y < h; y++) {
    for (let x = 0; x < w; x++, i += 4) {
      const j = y * stride + x
      out[j] = rgba[i + 2] / 127.5 - 1
      out[plane + j] = rgba[i + 1] / 127.5 - 1
      out[2 * plane + j] = rgba[i] / 127.5 - 1
    }
  }
  return out
}

export function decode(data, alphabet) {
  let last = -1,
    text = '',
    score = 0,
    count = 0
  for (let i = 0; i < data.length; i += alphabet.length) {
    let best = 0
    for (let k = 1; k < alphabet.length; k++) if (data[i + k] > data[i + best]) best = k
    if (best && best !== last) {
      text += alphabet[best]
      score += data[i + best]
      count++
    }
    last = best
  }
  return { text: text.trim(), score: count ? score / count : 0 }
}

// Connected components in the detector's shrunken text mask. Expand perpendicular
// to the baseline and use the second moments to straighten small camera tilts.
export function regions(prob, width, height, scaleX, scaleY) {
  const seen = new Uint8Array(prob.length)
  const stack = new Int32Array(prob.length)
  const boxes = []
  for (let start = 0; start < prob.length; start++) {
    if (seen[start] || prob[start] < 0.3) continue
    seen[start] = 1
    stack[0] = start
    let n = 1,
      l = width,
      t = height,
      r = 0,
      b = 0,
      score = 0,
      sx = 0,
      sy = 0,
      sxy = 0,
      sxx = 0
    for (let ptr = 0; ptr < n; ptr++) {
      const i = stack[ptr],
        x = i % width,
        y = (i / width) | 0
      l = Math.min(l, x)
      r = Math.max(r, x)
      t = Math.min(t, y)
      b = Math.max(b, y)
      score += prob[i]
      sx += x
      sy += y
      sxy += x * y
      sxx += x * x
      for (let yy = Math.max(0, y - 1); yy <= Math.min(height - 1, y + 1); yy++) {
        for (let xx = Math.max(0, x - 1); xx <= Math.min(width - 1, x + 1); xx++) {
          const k = yy * width + xx
          if (!seen[k] && prob[k] >= 0.3) {
            seen[k] = 1
            stack[n++] = k
          }
        }
      }
    }
    if (n < 12 || score / n < 0.48 || b - t < 2 || r - l < 2) continue
    const w = r - l + 1,
      h = b - t + 1
    let slope = (sxy - (sx * sy) / n) / (sxx - (sx * sx) / n)
    if (w < 2 * h || !Number.isFinite(slope) || Math.abs(slope) > 0.38 || Math.abs(slope * w) < 1.5)
      slope = 0
    let top = t,
      bottom = b
    const center = (l + r) / 2
    if (slope) {
      top = height
      bottom = 0
      for (let i = 0; i < n; i++) {
        const y = ((stack[i] / width) | 0) - ((stack[i] % width) - center) * slope
        top = Math.min(top, y)
        bottom = Math.max(bottom, y)
      }
    }
    const hh = bottom - top + 1
    const pad = (0.94 * w * hh) / (w + hh)
    boxes.push({
      cx: (center + 0.5) * scaleX,
      cy: ((top + bottom + 1) / 2) * scaleY,
      w: (w + 2 * pad) * scaleX,
      h: (hh + 2 * pad) * scaleY,
      angle: Math.atan((slope * scaleY) / scaleX),
    })
  }
  const rows = []
  for (const box of boxes.sort((a, b) => a.cy - b.cy)) {
    const row = rows.at(-1)
    if (row && Math.abs(row[0].cy - box.cy) < Math.min(row[0].h, box.h) * 0.45) row.push(box)
    else rows.push([box])
  }
  return rows.flatMap((row, y) => row.sort((a, b) => a.cx - b.cx).map((box) => ({ ...box, row: y })))
}
