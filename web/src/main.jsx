import React, { useRef, useState, useEffect } from 'react'
import { createRoot } from 'react-dom/client'
import {
  ArrowUpRight,
  Camera,
  CodeXml,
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
import { version } from '../package.json'
import './style.css'

const brand = (ui) => (ui.startsWith('zh') ? '映字舟' : 'GlyphSkiff')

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
          {brand(ui)}
          <span>OCR</span>
        </div>
        <div className="tools">
          <span className="trust">
            <ShieldCheck />
            {t('local')}
          </span>
          <Select icon={Globe2} label={t('ui')} value={ui} options={names} change={setUi} />
          {!android && (
            <a
              className="github"
              href={repo}
              target="_blank"
              rel="noreferrer"
              aria-label="GitHub"
              title="GitHub"
            >
              <CodeXml aria-hidden="true" />
              <span>GitHub</span>
            </a>
          )}
        </div>
      </div>
    </header>
  )
}

const sampleIcons = [NotebookPen, ListChecks, BookOpen]
function Start({ t, r, pick, camera, compact }) {
  function paste() {
    r.open(
      fromClipboard().catch(() => {
        throw Error('noPaste')
      })
    )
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
            <button key={i} onClick={() => r.open(demo(i, r.language))}>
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
  const [credits, setCredits] = useState()
  async function openNotices() {
    setNotice(true)
    if (credits || credits === null) return
    setCredits(null)
    try {
      // Response.text() decodes as UTF-8 even on hosts that omit the plain-text charset.
      const response = await fetch('./notices.txt')
      if (!response.ok) throw new Error('notices.txt')
      setCredits(await response.text())
    } catch {
      setCredits('')
    }
  }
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
    document.title = t('title') + ' · ' + brand(ui) + ' OCR'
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
            <a href={repo + '/releases/tag/v' + version} target="_blank" rel="noreferrer">
              {t('downloads')}
            </a>
          )}
          <button onClick={openNotices}>{t('notices')}</button>
        </div>
      </footer>
      {notice && (
        <dialog
          ref={(d) => {
            if (d && !d.open) d.showModal()
          }}
          aria-label={t('notices')}
          onClose={() => setNotice(false)}
        >
          <div className="row">
            <strong>
              {brand(ui)} {version} · {t('notices')}
            </strong>
            <div className="spacer" />
            <button aria-label="OK" onClick={() => setNotice(false)}>
              <X />
            </button>
          </div>
          {credits === '' ? (
            <p className="license-error" role="alert">
              {t('licenseError')}
              <button onClick={openNotices}>{t('retryLicenses')}</button>
            </p>
          ) : (
            <pre className="credits" aria-label={t('notices')} aria-busy={!credits} tabIndex={0}>
              {credits || '…'}
            </pre>
          )}
        </dialog>
      )}
    </div>
  )
}
createRoot(document.getElementById('root')).render(<App />)
