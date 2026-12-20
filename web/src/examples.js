// Render real raster inputs. The OCR result never comes from these strings.
const notes = [
  ['产品设计周会', '周三 14:30  会议室 A', '议题：移动端交互设计'],
  ['购物清单', '咖啡豆  250 g', '全麦面包  2 份', '鲜牛奶  1 L'],
  ['《春夜喜雨》节选 · 唐 · 杜甫', '好雨知时节，当春乃发生。', '随风潜入夜，润物细无声。'],
]
const english = [
  ['Design review', 'Wednesday 14:30', 'Room A, second floor'],
  ['Shopping list', 'Coffee beans  250 g', 'Whole milk  1 L', 'Green apples  4'],
  ['A spring morning', 'The garden is still.', 'Rain falls on the leaves.'],
]
export const colors = [
  ['#eef0ff', '#5e55c5'],
  ['#e1f6f0', '#257e6b'],
  ['#fff1df', '#975b26'],
]
export function demo(i, lang) {
  const lines = (lang === 'zh' || lang === 'zh-Hant' ? notes : english)[i]
  const canvas = document.createElement('canvas')
  canvas.width = 920
  canvas.height = 148 + lines.length * 86
  const ctx = canvas.getContext('2d')
  const [bg, ink] = colors[i]
  ctx.fillStyle = bg
  ctx.fillRect(0, 0, 920, canvas.height)
  ctx.fillStyle = '#ffffff'
  ctx.fillRect(28, 28, 864, canvas.height - 56)
  ctx.fillStyle = ink
  ctx.fillRect(82, 146, 735, 3)
  lines.forEach((line, n) => {
    ctx.font = (n ? '400 44px ' : 'bold 48px ') + 'Arial, "Microsoft YaHei", sans-serif'
    ctx.fillStyle = n ? '#20233e' : ink
    ctx.fillText(line, 82, 113 + n * 86)
  })
  return new Promise((resolve) => canvas.toBlob(resolve))
}
