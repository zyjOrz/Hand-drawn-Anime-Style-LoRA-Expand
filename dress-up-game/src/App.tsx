import { useCallback, useEffect, useRef, useState, type MouseEvent } from 'react'
import { Stage, type StageHandle } from './components/Stage'
import { Wardrobe } from './components/Wardrobe'
import { Welcome } from './components/Welcome'
import { InstallGuide, InstallHint } from './components/Install'
import { IconAddHome, IconBook, IconCamera, IconClose, IconDownload, IconReset, IconSave, IconShuffle, IconTrash } from './components/icons'
import { ITEM, ITEMS, REQUIRED, SCENES, nameOf, type Item } from './data/items'
import { lookThumb, takePhoto } from './engine/photo'
import { TEXT, setLang, text, useChosenLang, useLang, useText } from './i18n'
import { hideInstallHint, isIOS, keepOffline, promptInstall, useInstall } from './pwa'
import { useWardrobe } from './state/useWardrobe'

export function App() {
  const w = useWardrobe()
  const chosen = useChosenLang() !== null
  const lang = useLang()
  const t = useText()
  const [open, setOpen] = useState(false)
  const [ready, setReady] = useState(false)
  const [book, setBook] = useState(false)
  const [photo, setPhoto] = useState<{ url: string; name: string; blob: Blob } | null>(null)
  const [busy, setBusy] = useState(false)
  const [toast, setToast] = useState<{ text: string; key: number } | null>(null)
  const [caption, setCaption] = useState<{ item: Item; key: number } | null>(null)
  const [guide, setGuide] = useState(false)
  const { way, hinted } = useInstall()
  const stage = useRef<StageHandle>(null)
  const scene = SCENES.find((s) => s.id === w.scene) ?? SCENES[0]
  const title = nameOf(w.outfit, lang)

  const say = useCallback((text: string) => setToast({ text, key: Date.now() }), [])
  const onReady = useCallback(() => setReady(true), [])
  const onError = useCallback((m: string) => { setReady(true); say(m) }, [say])
  useEffect(() => {
    if (!toast) return
    const timer = setTimeout(() => setToast(null), 2200)
    return () => clearTimeout(timer)
  }, [toast])
  useEffect(() => {
    if (!caption) return
    const timer = setTimeout(() => setCaption(null), 3000)
    return () => clearTimeout(timer)
  }, [caption])
  useEffect(() => {
    if (chosen && !w.stored) say(text().notStored)
  }, [chosen, w.stored, say])
  useEffect(() => {
    const esc = (e: KeyboardEvent) => e.key === 'Escape' && (setBook(false), setPhoto(null), setGuide(false))
    addEventListener('keydown', esc)
    return () => removeEventListener('keydown', esc)
  }, [])

  const wearItem = (id: string) => {
    const item = ITEM.get(id)!
    const takingOff = w.outfit[item.slot] === id && !REQUIRED.includes(item.slot)
    setCaption(takingOff ? null : { item, key: Date.now() })
    w.toggle(id)
  }
  // Once the first look is on screen, quietly download the rest so every tap answers at once.
  useEffect(() => {
    if (!ready || !chosen) return
    let live = true
    const run = async () => {
      for (const src of ITEMS.flatMap((i) => i.layers.map((l) => l.src))) {
        if (!live) return
        await fetch(src, { priority: 'low' }).then((r) => r.blob()).catch(() => {})
      }
    }
    const timer = setTimeout(run, 1200)
    void keepOffline(() => say(text().offline))
    return () => { live = false; clearTimeout(timer) }
  }, [ready, chosen, say])
  const save = () => {
    const fig = stage.current?.snapshot()
    if (!fig) return
    w.saveLook({ outfit: w.outfit, scene: w.scene, image: lookThumb(fig) })
    stage.current?.celebrate()
    say(t.saved)
  }
  const snap = async () => {
    const fig = stage.current?.snapshot()
    if (!fig || !scene || busy) return
    setBusy(true)
    try {
      const blob = await takePhoto(fig, scene.src, title)
      setPhoto({ url: URL.createObjectURL(blob), name: t.photoFile(title), blob })
    } catch (e) {
      say((e as Error).message)
    } finally {
      setBusy(false)
    }
  }
  // iPhones have no plain download once the game runs from the home screen; the share sheet saves straight to the album.
  const savePhoto = (e: MouseEvent) => {
    if (!photo || !isIOS) return
    const files = [new File([photo.blob], photo.name, { type: 'image/png' })]
    if (!navigator.canShare?.({ files })) return
    e.preventDefault()
    navigator.share({ files }).catch((err: Error) => { if (err.name !== 'AbortError') say(t.shareFailed) })
  }
  const install = () => {
    if (way === 'prompt') void promptInstall()
    else { hideInstallHint(); setBook(false); setGuide(true) }
  }
  const closePhoto = () => { if (photo) URL.revokeObjectURL(photo.url); setPhoto(null) }

  return (
    <main className={`game ${open ? 'drawer-open' : ''} ${ready ? 'is-ready' : ''}`}>
      <div className="surround" style={{ backgroundImage: `url(${scene?.src})` }} aria-hidden="true" />
      <div className="phone">
        <div className="scenes" aria-hidden="true">
          {SCENES.map((s) => <div key={s.id} className={`scene ${s.id === scene?.id ? 'on' : ''}`} style={{ backgroundImage: `url(${s.src})` }} />)}
          <div className="scene-light" />
        </div>
        <Stage outfit={w.outfit} handle={stage} onReady={onReady} onError={onError} />

        {!chosen ? <Welcome /> : <>
        <header className="top">
          <div className="crest">
            <h1>{t.title}</h1>
            <p key={title}>{title}</p>
          </div>
          <div className="top-buttons">
            <button className="round lang" onClick={() => setLang(lang === 'zh' ? 'en' : 'zh')} aria-label={t.switchTo}>{t.switchMark}</button>
            <button className="round" onClick={() => { setToast(null); setBook(true) }} aria-label={t.openBook}>
              <IconBook />{w.looks.length > 0 && <i className="count">{w.looks.length}</i>}
            </button>
          </div>
        </header>

        {ready && way && !hinted && !open && <InstallHint onInstall={install} onClose={hideInstallHint} />}

        <nav className="actions" aria-label={t.actions}>
          <button className="action" onClick={save}><span className="round"><IconSave /></span>{t.save}</button>
          <button className="action" onClick={w.shuffle}><span className="round"><IconShuffle /></span>{t.shuffle}</button>
          <button className="action" onClick={w.reset}><span className="round"><IconReset /></span>{t.reset}</button>
          <button className="action" onClick={snap} disabled={busy}><span className="round"><IconCamera /></span>{t.photo}</button>
        </nav>

        <Wardrobe outfit={w.outfit} scene={w.scene} open={open} onOpen={setOpen} onItem={wearItem} onScene={w.setScene} />
        </>}

        {caption && (
          <div className="caption" key={caption.key} data-stars={caption.item.stars} aria-live="polite">
            <b>{caption.item.name[lang]}</b><span>{caption.item.note[lang]}</span>
          </div>
        )}

        {book && (
          <div className="sheet" role="dialog" aria-modal="true" aria-label={t.book}>
            <div className="sheet-head"><h2>{t.book}</h2><button className="round" onClick={() => setBook(false)} aria-label={t.closeBook}><IconClose /></button></div>
            {w.looks.length === 0 ? (
              <div className="empty"><p>{t.emptyTitle}</p><span>{t.emptyNote}</span></div>
            ) : (
              <div className="looks">
                {w.looks.map((l) => (
                  <figure key={l.id} className="look">
                    <button className="look-wear" onClick={() => { w.wear(l.outfit, l.scene); setBook(false) }} aria-label={t.wear(nameOf(l.outfit, lang))}>
                      <img src={l.image} alt="" style={{ backgroundImage: `url(${SCENES.find((s) => s.id === l.scene)?.thumb})` }} />
                    </button>
                    <figcaption>{nameOf(l.outfit, lang)}<button onClick={() => w.removeLook(l.id)} aria-label={t.remove(nameOf(l.outfit, lang))}><IconTrash /></button></figcaption>
                  </figure>
                ))}
              </div>
            )}
            {way && <button className="install-row" onClick={install}><IconAddHome />{t.installRow}</button>}
          </div>
        )}
        {guide && way && way !== 'prompt' && <InstallGuide way={way} onClose={() => setGuide(false)} />}
        {photo && (
          <div className="sheet photo" role="dialog" aria-modal="true" aria-label={t.portrait}>
            <img src={photo.url} alt={t.portraitOf(title)} />
            <div className="photo-row">
              <a className="gold-btn" href={photo.url} download={photo.name} onClick={savePhoto}><IconDownload />{t.savePhoto}</a>
              <button className="ghost-btn" onClick={closePhoto}>{t.keepStyling}</button>
            </div>
          </div>
        )}
        {toast && <div className="toast" role="status" key={toast.key}>{toast.text}</div>}
        <div className="curtain" aria-hidden="true"><span>{t.title}{!chosen && <small lang="en">{TEXT.en.title}</small>}</span></div>
      </div>
    </main>
  )
}
