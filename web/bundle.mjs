import { copyFile, cp, mkdir, readFile, readdir, writeFile, rm, realpath } from 'node:fs/promises'
import { createHash } from 'node:crypto'

const json = async (path) => JSON.parse(await readFile(path, 'utf8'))
const { version } = await json('package.json')
const { packs } = await json('build/assets/catalog.json')
await mkdir('dist/engine', { recursive: true })
for (const model of Object.values(packs)) {
  for (const name of [model.file, model.alphabet].filter(Boolean)) {
    await copyFile('build/assets/' + name, 'dist/engine/' + name)
  }
}
for (const file of ['ort.wasm.min.mjs', 'ort-wasm-simd-threaded.mjs', 'ort-wasm-simd-threaded.wasm']) {
  await copyFile('node_modules/onnxruntime-web/dist/' + file, 'dist/engine/' + file)
}
for (const file of ['worker.mjs', 'pixels.mjs']) await copyFile('src/' + file, 'dist/engine/' + file)
await copyFile('../docs/icon.png', 'dist/icon.png')
let notices = 'GlyphSkiff OCR · 映字舟 ' + version + '\n\n' + (await readFile('../LICENSE', 'utf8'))
for (const pkg of ['react', 'react-dom', 'scheduler', 'lucide-react']) {
  notices +=
    '\n\n' +
    pkg +
    ' ' +
    (await json('node_modules/' + pkg + '/package.json')).version +
    '\n' +
    (await readFile('node_modules/' + pkg + '/LICENSE', 'utf8'))
}
for (const name of (await readdir('licenses')).sort()) {
  notices += '\n\n' + name + '\n' + (await readFile('licenses/' + name, 'utf8'))
}
const { version: viteVersion } = await json('node_modules/vite/package.json')
const compatibility = await readFile('licenses/vite-modulepreload.txt', 'utf8')
for (const required of [
  'Vite ' + viteVersion,
  'VoidZero Inc. and Vite contributors',
  'Copyright (C) 2018-2021 Guy Bedford',
]) {
  if (!compatibility.includes(required) || !notices.includes(required))
    throw new Error('Review the modulepreload attribution before shipping: ' + required)
}
await writeFile('dist/notices.txt', notices)
const out = new URL('build/extension/', import.meta.url)
await mkdir(out, { recursive: true })
const { resolve } = await import('node:path')
if ((await realpath(out)) !== resolve(await realpath('.'), 'build', 'extension'))
  throw Error('Unexpected extension directory')
await rm(out, { recursive: true, force: true })
await cp('dist', 'build/extension', { recursive: true, force: true })
await cp('extension', 'build/extension', { recursive: true, force: true })
const manifest = await json('extension/manifest.json')
await writeFile('build/extension/manifest.json', JSON.stringify({ ...manifest, version }, null, 2))
await writeFile('dist/.nojekyll', '')
const shell = [
  'index.html',
  'icon.png',
  'scan.svg',
  'notices.txt',
  ...(await readdir('dist/assets')).map((x) => 'assets/' + x),
]
const hash = createHash('sha256')
for (const name of [...shell, 'engine/worker.mjs', 'engine/pixels.mjs'])
  hash.update(await readFile('dist/' + name))
const sw = await readFile('service-worker.js', 'utf8')
await writeFile(
  'dist/sw.js',
  'const VERSION = "' +
    hash.digest('hex').slice(0, 16) +
    '", SHELL = ' +
    JSON.stringify(shell) +
    ';\n' +
    sw
)
console.log('GlyphSkiff ' + version + ' • dist/ and build/extension/')
