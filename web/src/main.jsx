import React, { useRef, useState, useEffect } from 'react'
import { createRoot } from 'react-dom/client'
import {
  ArrowUpRight,
  Camera,
  Check,
  ChevronDown,
  Clipboard,
  Copy,
  Download,
  FileText,
  Globe2,
  Image as Photo,
  Languages,
  ListChecks,
  NotebookPen,
  RefreshCw,
  RotateCw,
  ScanText,
  ShieldCheck,
  TextWrap,
  Undo2,
  Upload,
  X,
  LoaderCircle,
  BookOpen,
  ArrowLeft,
} from 'lucide-react'
import { useReader, languages } from './useReader'
import { translate, locale, names, writePreference } from './strings'
import { repo, android, extension, fromClipboard, save } from './inputs'
import { demo } from './examples'
import './style.css'

function Select({ icon: Icon, value, label, options, change, disabled = false }) {
  return (
    <label className="select" title={label}>
      <Icon />
      <span>{options[value]}</span>
      <ChevronDown size={15} />
      <select
        value={value}
        aria-label={label}
        disabled={disabled}
        onChange={(e) => change(e.target.value)}
      >
        {Object.entries(options).map(([k, v]) => (
          <option key={k} value={k}>
            {v}
          </option>
        ))}
      </select>
    </label>
  )
}

function Header({ ui, setUi, t }) {
  return (
    <header>
      <div className="bar">
        <div className="brand">
          <img src="./icon.png" alt="" />
          {ui.startsWith('zh') ? '拾字' : 'ShiziDesk'}
          <span>OCR</span>
        </div>
        <div className="tools">
          <span className="trust">
            <ShieldCheck />
            {t('local')}
          </span>
          <Select icon={Globe2} label={t('ui')} value={ui} options={names} change={setUi} />
          {!android && (
            <a className="github" href={repo} target="_blank" rel="noreferrer" aria-label="GitHub">
              <svg viewBox="0 0 24 24" fill="currentColor">
                <path d="M12 .8a11.5 11.5 0 0 0-3.64 22.41c.58.11.79-.25.79-.56v-2.13c-3.2.7-3.87-1.36-3.87-1.36-.52-1.33-1.28-1.68-1.28-1.68-1.05-.72.08-.7.08-.7 1.15.08 1.76 1.19 1.76 1.19 1.03 1.77 2.7 1.26 3.36.96.1-.74.4-1.25.73-1.54-2.55-.29-5.24-1.28-5.24-5.69 0-1.26.45-2.28 1.19-3.09-.12-.29-.52-1.46.11-3.05 0 0 .97-.31 3.16 1.18a10.9 10.9 0 0 1 5.76 0c2.19-1.49 3.16-1.18 3.16-1.18.63 1.59.23 2.76.11 3.05.74.81 1.19 1.83 1.19 3.09 0 4.42-2.69 5.39-5.26 5.68.41.36.78 1.06.78 2.14v3.13c0 .31.21.68.8.56A11.5 11.5 0 0 0 12 .8Z" />
              </svg>
            </a>
          )}
        </div>
      </div>
    </header>
  )
}

const sampleIcons = [NotebookPen, ListChecks, BookOpen]
function Start({ t, r, pick, camera, compact }) {
  async function paste() {
    try {
      r.open(await fromClipboard())
    } catch {
      r.setError('noPaste')
    }
  }
  const mobile = compact || android
  return (
    <>
      <div className="dropzone" onClick={pick}>
        <img src="./scan.svg" className="scan" alt="" draggable="false" />
        <h2>{t(mobile ? 'mobile' : 'drop')}</h2>
        <p>PNG · JPG · WebP · BMP · GIF &nbsp; / &nbsp; ≤ 20 MB</p>
        <div className="actions" onClick={(e) => e.stopPropagation()}>
          <button className="primary" onClick={mobile ? camera : pick}>
            {mobile ? <Camera /> : <Upload />}
            {t(mobile ? 'camera' : 'open')}
          </button>
          <button onClick={mobile ? pick : paste}>
            {mobile ? <Photo /> : <Clipboard />}
            {t(mobile ? 'gallery' : 'paste')}
            {!mobile && <kbd>{/Mac/.test(navigator.platform) ? '⌘ V' : 'Ctrl V'}</kbd>}
          </button>
        </div>
      </div>
      <section className="examples">
        <h3>{t('examples')}</h3>
        <div>
          {sampleIcons.map((Icon, i) => (
            <button key={i} onClick={async () => r.open(await demo(i, r.language))}>
              <span>
                <Icon />
              </span>
              {t('sample' + (i + 1))}
              <ArrowUpRight className="arrow" />
            </button>
          ))}
        </div>
      </section>
    </>
  )
}
function Viewer({ t, r, pick }) {
  const [mark, toggle] = useState(true)
  const { source: s, stage, busy } = r
  return (
    <section className="panel">
      <div className="row">
        <h2>
          <Photo />
          {t('original')}
        </h2>
        <small>
          {s.width} × {s.height}
        </small>
        <div className="spacer" />
        <button
          aria-pressed={mark}
          title={t('mark')}
          aria-label={t('mark')}
          onClick={() => toggle(!mark)}
        >
          <ScanText />
        </button>
        <button disabled={busy} title={t('rotate')} aria-label={t('rotate')} onClick={r.rotate}>
          <RotateCw />
        </button>
      </div>
      <div className="preview">
        <div className="frame" style={{ aspectRatio: s.width + '/' + s.height }}>
          <img src={s.url} alt={t('original')} />
          {mark &&
            stage.lines?.map(({ cx, cy, w, h, angle, text }, i) => (
              <span
                className="box"
                key={i}
                title={text}
                style={{
                  left: ((cx - w / 2) / s.width) * 100 + '%',
                  top: ((cy - h / 2) / s.height) * 100 + '%',
                  width: (w / s.width) * 100 + '%',
                  height: (h / s.height) * 100 + '%',
                  transform: 'rotate(' + angle + 'rad)',
                }}
              />
            ))}
          {busy && <div className="beam" />}
        </div>
      </div>
      <div className="row bottom">
        <button disabled={busy} onClick={pick}>
          <Photo />
          {t('replace')}
        </button>
        {android && (
          <button disabled={busy} onClick={() => android.camera()}>
            <Camera />
            {t('camera')}
          </button>
        )}
        <div className="spacer" />
        <button disabled={busy} onClick={r.again}>
          <RefreshCw />
          {t('again')}
        </button>
      </div>
    </section>
  )
}

function Editor({ r, t }) {
  const { stage, busy, text, setText } = r
  const [original, setOriginal] = useState('')
  const [copied, showCopy] = useState(false)
  const field = useRef()
  useEffect(() => {
    if (busy) setOriginal('')
    showCopy(false)
  }, [busy, text])
  async function copy() {
    try {
      if (android) android.copy(text)
      else await navigator.clipboard.writeText(text)
    } catch {
      field.current.focus()
      field.current.select()
      if (!document.execCommand('copy')) {
        r.setError('failed')
        return
      }
    }
    showCopy(true)
    setTimeout(() => showCopy(false), 1800)
  }
  function merge() {
    setOriginal(original ? '' : text)
    setText(
      original ||
        text.replace(
          /([^\s])\s*\n\s*(?=\S)/gu,
          (s, a, offset, all) =>
            a + (/[\u3040-\u9fff，。！？]/.test(a + all[offset + s.length]) ? '' : ' ')
        )
    )
  }
  return (
    <section className="panel">
      <div className="row">
        <h2>
          <FileText />
          {t('result')}
        </h2>
        <div className="spacer" />
        <button disabled={!original && !text.includes('\n')} onClick={merge}>
          {original ? <Undo2 /> : <TextWrap />}
          {t(original ? 'undo' : 'merge')}
        </button>
      </div>
      {busy ? (
        <div className="progress" role="status">
          <LoaderCircle />
          {t(stage.stage)}
          {stage.total && (
            <>
              <span>
                {stage.step} / {stage.total}
              </span>
              <progress value={stage.step} max={stage.total} />
            </>
          )}
        </div>
      ) : (
        <textarea
          ref={field}
          spellCheck="false"
          aria-label={t('result')}
          placeholder={stage.stage === 'done' ? t('empty') : ''}
          value={text}
          onChange={(e) => {
            setText(e.target.value)
            setOriginal('')
          }}
        />
      )}
      <div className="row bottom">
        <small>
          {[...text].length} {t('chars')}
        </small>
        <div className="spacer" />
        <button
          aria-label={t('save')}
          title={t('save')}
          disabled={!text}
          onClick={() => save(text).catch(() => r.setError('failed'))}
        >
          <Download />
          <span className="save">{t('save')}</span>
        </button>
        <button className="primary" disabled={!text} onClick={copy}>
          {copied ? <Check /> : <Copy />}
          {t(copied ? 'copied' : 'copy')}
        </button>
      </div>
    </section>
  )
}

const choices = Object.fromEntries(
  Object.entries(languages).map(([id, v]) => [id, id === 'zh' ? '中文 + English' : v.label])
)
function App() {
  const [ui, chooseUi] = useState(locale)
  const [compact, setCompact] = useState(
    () => matchMedia('(max-width: 700px), (pointer: coarse)').matches
  )
  const [drag, setDrag] = useState(false)
  const [notice, setNotice] = useState(false)
  const r = useReader(),
    t = translate(ui),
    file = useRef(),
    cam = useRef()
  const pick = () => (android ? android.gallery() : file.current.click())
  const takePhoto = () => (android ? android.camera() : cam.current.click())
  const input = (e) => {
    const f = e.target.files[0]
    e.target.value = ''
    if (f) r.open(f)
  }
  const error = r.error || (r.stage.limited ? 'limited' : '')

  useEffect(() => {
    document.documentElement.lang = ui
    document.title = t('title') + ' · ShiziDesk OCR'
    writePreference('shizi-ui', ui)
  }, [ui])
  useEffect(() => {
    const query = matchMedia('(max-width: 700px), (pointer: coarse)')
    const changed = (e) => setCompact(e.matches)
    query.addEventListener('change', changed)
    return () => query.removeEventListener('change', changed)
  }, [])
  return (
    <div
      className={'app' + (drag ? ' dragging' : '')}
      onDragOver={(e) => {
        e.preventDefault()
        setDrag(true)
      }}
      onDragLeave={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget)) setDrag(false)
      }}
      onDrop={(e) => {
        e.preventDefault()
        setDrag(false)
        r.open(e.dataTransfer.files[0])
      }}
    >
      <Header {...{ ui, setUi: chooseUi, t }} />
      <input type="file" hidden ref={file} accept="image/*" onChange={input} />
      <input type="file" hidden ref={cam} accept="image/*" capture="environment" onChange={input} />
      <main className={r.source ? 'opened' : ''}>
        <div className="toolbar">
          {r.source && (
            <button
              className="back"
              aria-label={t('reset')}
              title={t('reset')}
              disabled={Boolean(android && r.busy)}
              onClick={r.clear}
            >
              <ArrowLeft />
            </button>
          )}
          <h1>{t('title')}</h1>
          <div className="spacer" />
          <div className="language">
            <span>{t('lang')}</span>
            <Select
              icon={Languages}
              value={r.language}
              options={choices}
              change={r.changeLanguage}
              label={t('lang')}
              disabled={r.busy}
            />
          </div>
        </div>
        {error && (
          <div className="alert" role="alert">
            {t(error)}
            {r.error && (
              <button aria-label="OK" onClick={() => r.setError('')}>
                <X />
              </button>
            )}
          </div>
        )}
        {!r.source ? (
          <Start {...{ r, t, pick, camera: takePhoto, compact }} />
        ) : (
          <div className="workspace">
            <Viewer {...{ r, t, pick }} />
            <Editor {...{ r, t }} />
          </div>
        )}
      </main>
      <footer>
        <span>
          <ShieldCheck />
          {t('private')}
        </span>
        <div>
          {!android && !extension && (
            <a href={repo + '/releases/tag/v2.3.0'} target="_blank" rel="noreferrer">
              {t('downloads')}
            </a>
          )}
          <button onClick={() => setNotice(true)}>{t('notices')}</button>
        </div>
      </footer>
      {notice && (
        <dialog
          ref={(d) => {
            if (d && !d.open) d.showModal()
          }}
          onClose={() => setNotice(false)}
        >
          <div className="row">
            <strong>ShiziDesk 2.3.0 · {t('notices')}</strong>
            <div className="spacer" />
            <button aria-label="OK" onClick={() => setNotice(false)}>
              <X />
            </button>
          </div>
          <iframe title={t('notices')} src="./notices.txt" sandbox="" />
        </dialog>
      )}
    </div>
  )
}
createRoot(document.getElementById('root')).render(<App />)
