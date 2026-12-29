import { useCallback, useEffect, useRef, useState, type MouseEvent } from 'react'
import { Stage, type StageHandle } from './components/Stage'
import { Wardrobe } from './components/Wardrobe'
import { InstallGuide, InstallHint } from './components/Install'
import { IconAddHome, IconBook, IconCamera, IconClose, IconDownload, IconReset, IconSave, IconShuffle, IconTrash } from './components/icons'
import { ITEM, ITEMS, REQUIRED, SCENES, type Item } from './data/items'
import { lookThumb, takePhoto } from './engine/photo'
import { hideInstallHint, isIOS, keepOffline, promptInstall, useInstall } from './pwa'
import { useWardrobe } from './state/useWardrobe'

export function App() {
  const w = useWardrobe()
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
  const title = (w.outfit.dress && ITEM.get(w.outfit.dress)?.name) || ITEM.get(w.outfit.hair ?? '')?.name || '未命名穿搭'

  const say = useCallback((text: string) => setToast({ text, key: Date.now() }), [])
  const onReady = useCallback(() => setReady(true), [])
  const onError = useCallback((m: string) => { setReady(true); say(m) }, [say])
  useEffect(() => {
    if (!toast) return
    const t = setTimeout(() => setToast(null), 2200)
    return () => clearTimeout(t)
  }, [toast])
  useEffect(() => {
    if (!caption) return
    const t = setTimeout(() => setCaption(null), 3000)
    return () => clearTimeout(t)
  }, [caption])
  useEffect(() => {
    if (!w.stored) say('浏览器禁止了本地存储，离开页面后搭配不会保留')
  }, [w.stored, say])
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
    if (!ready) return
    let live = true
    const run = async () => {
      for (const src of ITEMS.flatMap((i) => i.layers.map((l) => l.src))) {
        if (!live) return
        await fetch(src, { priority: 'low' }).then((r) => r.blob()).catch(() => {})
      }
    }
    const t = setTimeout(run, 1200)
    void keepOffline(() => say('已存到这台设备，断网也能玩'))
    return () => { live = false; clearTimeout(t) }
  }, [ready, say])
  const save = () => {
    const fig = stage.current?.snapshot()
    if (!fig) return
    w.saveLook({ name: title, outfit: w.outfit, scene: w.scene, image: lookThumb(fig) })
    stage.current?.celebrate()
    say('已收入搭配册')
  }
  const snap = async () => {
    const fig = stage.current?.snapshot()
    if (!fig || !scene || busy) return
    setBusy(true)
    try {
      const blob = await takePhoto(fig, scene.src, title)
      setPhoto({ url: URL.createObjectURL(blob), name: `月下衣坊-${title}.png`, blob })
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
    navigator.share({ files }).catch((err: Error) => { if (err.name !== 'AbortError') say('没能打开分享，长按照片也可以保存') })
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

        <header className="top">
          <div className="crest">
            <h1>月下衣坊</h1>
            <p key={title}>{title}</p>
          </div>
          <button className="round" onClick={() => { setToast(null); setBook(true) }} aria-label="打开搭配册">
            <IconBook />{w.looks.length > 0 && <i className="count">{w.looks.length}</i>}
          </button>
        </header>

        {ready && way && !hinted && !open && <InstallHint onInstall={install} onClose={hideInstallHint} />}

        <nav className="actions" aria-label="搭配操作">
          <button className="action" onClick={save}><span className="round"><IconSave /></span>保存</button>
          <button className="action" onClick={w.shuffle}><span className="round"><IconShuffle /></span>随机</button>
          <button className="action" onClick={w.reset}><span className="round"><IconReset /></span>重置</button>
          <button className="action" onClick={snap} disabled={busy}><span className="round"><IconCamera /></span>拍照</button>
        </nav>

        <Wardrobe outfit={w.outfit} scene={w.scene} open={open} onOpen={setOpen} onItem={wearItem} onScene={w.setScene} />

        {caption && (
          <div className="caption" key={caption.key} data-stars={caption.item.stars} aria-live="polite">
            <b>{caption.item.name}</b><span>{caption.item.note}</span>
          </div>
        )}

        {book && (
          <div className="sheet" role="dialog" aria-modal="true" aria-label="搭配册">
            <div className="sheet-head"><h2>搭配册</h2><button className="round" onClick={() => setBook(false)} aria-label="关闭搭配册"><IconClose /></button></div>
            {w.looks.length === 0 ? (
              <div className="empty"><p>还没有收藏的搭配</p><span>为她换好衣服，点“保存”就会收进这里。</span></div>
            ) : (
              <div className="looks">
                {w.looks.map((l) => (
                  <figure key={l.id} className="look">
                    <button className="look-wear" onClick={() => { w.wear(l.outfit, l.scene); setBook(false) }} aria-label={`换上 ${l.name}`}>
                      <img src={l.image} alt="" style={{ backgroundImage: `url(${SCENES.find((s) => s.id === l.scene)?.thumb})` }} />
                    </button>
                    <figcaption>{l.name}<button onClick={() => w.removeLook(l.id)} aria-label={`删除 ${l.name}`}><IconTrash /></button></figcaption>
                  </figure>
                ))}
              </div>
            )}
            {way && <button className="install-row" onClick={install}><IconAddHome />把衣坊装到桌面</button>}
          </div>
        )}
        {guide && way && way !== 'prompt' && <InstallGuide way={way} onClose={() => setGuide(false)} />}
        {photo && (
          <div className="sheet photo" role="dialog" aria-modal="true" aria-label="照片">
            <img src={photo.url} alt={`${title} 的写真`} />
            <div className="photo-row">
              <a className="gold-btn" href={photo.url} download={photo.name} onClick={savePhoto}><IconDownload />保存照片</a>
              <button className="ghost-btn" onClick={closePhoto}>继续搭配</button>
            </div>
          </div>
        )}
        {toast && <div className="toast" role="status" key={toast.key}>{toast.text}</div>}
        <div className="curtain" aria-hidden="true"><span>月下衣坊</span></div>
      </div>
    </main>
  )
}
