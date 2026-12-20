import { useEffect, useRef, useState } from 'react'
import catalog from '../build/assets/catalog.json'
import { prepare, engineURL, android, boot, offlineReady } from './inputs'
import { locale, readPreference, writePreference } from './strings'

export const languages = catalog.languages
const getLanguage = () => {
  const code = readPreference('shizi-language')
  return Object.hasOwn(languages, code) ? code : locale()
}
export function useReader() {
  const [language, setLanguage] = useState(getLanguage)
  const [source, setSource] = useState(null)
  const [stage, setStage] = useState({})
  const [text, setText] = useState('')
  const [error, setError] = useState('')
  const input = useRef(null),
    serial = useRef(0),
    worker = useRef(null),
    lang = useRef(language)
  const busy = ['loading', 'reading', 'detecting'].includes(stage.stage)
  function clear() {
    ++serial.current
    worker.current?.terminate()
    worker.current = null
    input.current = null
    setSource(null)
    setError('')
    setText('')
    setStage({})
  }
  async function read(image, code) {
    const ticket = ++serial.current
    setStage({ stage: 'loading' })
    setText('')
    setError('')
    function finish(message) {
      if (ticket !== serial.current) return
      const { stage, lines } = message
      setStage(message)
      if (stage === 'done' || stage.endsWith('Error')) image.processing = false
      if (stage === 'done') {
        setText(
          lines
            .map((line, i) => (i ? (line.row === lines[i - 1].row ? '  ' : '\n') : '') + line.text)
            .join('')
        )
      } else if (stage.endsWith('Error')) {
        setError(stage)
        worker.current?.terminate()
        worker.current = null
      }
    }
    try {
      await offlineReady
      const bitmap = await createImageBitmap(image.file)
      if (ticket !== serial.current) {
        bitmap.close()
        return
      }
      const data = { image: bitmap, det: catalog.packs.det, rec: catalog.packs[languages[code].model] }
      // The app's local WebView asset handler is tied to the main document.
      if (android) {
        const { recognize } = await import(/* @vite-ignore */ engineURL.href)
        await recognize(data, finish)
      } else {
        worker.current ??= new Worker(engineURL, { type: 'module' })
        worker.current.onmessage = (e) => finish(e.data)
        worker.current.onerror = () => finish({ stage: 'loadError' })
        worker.current.postMessage(data, [bitmap])
      }
    } catch (error) {
      console.error(String(error))
      finish({ stage: 'loadError' })
    }
  }
  async function open(blob, rotate = false) {
    if (android && input.current?.processing) return
    const ticket = ++serial.current
    if (input.current?.processing) {
      worker.current?.terminate()
      worker.current = null
      input.current.processing = false
    }
    try {
      const image = await prepare(await blob, rotate)
      if (ticket !== serial.current) return
      input.current = image
      setSource({ ...image, url: URL.createObjectURL(image.file) })
      await start(image, lang.current)
    } catch (error) {
      if (ticket === serial.current) {
        setStage({})
        setError(error?.message === 'noPaste' ? 'noPaste' : 'badFile')
      }
    }
  }
  async function start(image, code) {
    image.processing = true
    await read(image, code)
  }
  useEffect(
    () => () => {
      if (source) URL.revokeObjectURL(source.url)
    },
    [source]
  )
  useEffect(() => {
    boot(open, setError)
    const paste = (event) => {
      const f = event.clipboardData.files[0]
      if (f) {
        event.preventDefault()
        open(f)
      }
    }
    window.addEventListener('paste', paste)
    return () => {
      window.removeEventListener('paste', paste)
      worker.current?.terminate()
    }
  }, [])
  function changeLanguage(code) {
    setLanguage(code)
    lang.current = code
    writePreference('shizi-language', code)
    if (input.current) start(input.current, code)
  }
  return {
    source,
    language,
    changeLanguage,
    open,
    clear,
    busy,
    text,
    setText,
    error,
    setError,
    stage,
    again: () => start(input.current, lang.current),
    rotate: () => open(input.current.file, true),
  }
}
