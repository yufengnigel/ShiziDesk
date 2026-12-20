import { test } from 'node:test'
import assert from 'node:assert/strict'
import { decode, planar, regions } from '../src/pixels.mjs'

test('BGR with a padded column', () => {
  assert.deepEqual([...planar([255, 0, 0, 255], 1, 1, 2)], [-1, 0, -1, 0, 1, 0])
})
test('CTC collapses adjacent duplicates but preserves explicit repeats', () => {
  assert.equal(decode([0, 1, 0, 1, 1, 0, 0, 1], ['', '字']).text, '字字')
  assert.equal(decode([1, 0, 1, 0], ['', '字']).score, 0)
})
test('reading order and component coordinates survive resizing', () => {
  const logits = new Float32Array(100 * 80)
  function rect(x, y) {
    for (let j = y; j < y + 8; j++) logits.fill(0.99, j * 100 + x, j * 100 + x + 15)
  }
  rect(60, 5)
  rect(10, 7)
  rect(4, 44)
  const boxes = regions(logits, 100, 80, 2, 2)
  assert.deepEqual(
    boxes.map((b) => [b.cx, b.row]),
    [
      [35, 0],
      [135, 0],
      [23, 1],
    ]
  )
  assert.equal(regions(new Float32Array(100), 10, 10, 1, 1).length, 0)
})
