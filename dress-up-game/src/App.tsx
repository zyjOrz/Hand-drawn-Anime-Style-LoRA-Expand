import { useCallback, useEffect, useRef, useState, type MouseEvent } from 'react'
import { Stage, type StageHandle } from './components/Stage'
import { Wardrobe } from './components/Wardrobe'
import { Welcome } from './components/Welcome'
import { DailyBrief } from './components/DailyBrief'
import { Goal } from './components/Goal'
import { InstallGuide, InstallHint } from './components/Install'
import { Story, type StoryTab } from './components/Story'
import { Talk } from './components/Talk'
import { Verdict } from './components/Verdict'
import { IconAddHome, IconBook, IconCamera, IconClose, IconDaily, IconDownload, IconLetter, IconReset, IconSave, IconShare, IconShuffle, IconStory, IconTrash } from './components/icons'
import { dailyFor, dateLabel, dayKey, scoreDaily, type Daily } from './data/daily'
import { ITEM, ITEMS, REQUIRED, SCENES, SETS, nameOf, wholeSet, type Item } from './data/items'
import { STAGES, type FullStage } from './data/story'
import { PASS, TAGS, score, tagsOf, type Score } from './data/style'
import { dailyCard, lookThumb, takePhoto } from './engine/photo'
import { TEXT, setLang, text, useChosenLang, useLang, useText } from './i18n'
import { hideInstallHint, isIOS, keepOffline, promptInstall, useInstall } from './pwa'
import { isOpen, useProgress } from './state/useProgress'
import { useWardrobe } from './state/useWardrobe'

type End = 'best' | 'good' | 'miss' | 'secret'
/** What is being played, if anything. Without it the wardrobe is free to browse. */
type Play =
  | { mode: 'stage'; stage: FullStage; step: 'intro' | 'dress' | 'reread' | 'end' | 'verdict'; result?: { score: Score; end: End; fresh: boolean; record: boolean } }
  | { mode: 'daily'; day: Daily; step: 'dress' | 'verdict'; result?: { score: Score; record: boolean } }

export function App() {
  const w = useWardrobe()
  const progress = useProgress()
  const chosen = useChosenLang() !== null
  const lang = useLang()
  const t = useText()
  const [open, setOpen] = useState(false)
  const [ready, setReady] = useState(false)
  const [book, setBook] = useState(false)
  const [photo, setPhoto] = useState<{ url: string; name: string; blob: Blob; card?: boolean } | null>(null)
  const [busy, setBusy] = useState(false)
  const [toast, setToast] = useState<{ text: string; key: number } | null>(null)
  const [caption, setCaption] = useState<{ item: Item; key: number } | null>(null)
  const [guide, setGuide] = useState(false)
  const [play, setPlay] = useState<Play | null>(null)
  const [map, setMap] = useState<StoryTab | null>(null)
  const [brief, setBrief] = useState<Daily | null>(null)
  const [near, setNear] = useState(false)
  const { way, hinted } = useInstall()
  const stage = useRef<StageHandle>(null)
  const sceneId = play?.mode === 'stage' ? play.stage.chapter.scene : (play?.day.scene ?? w.scene)
  const scene = SCENES.find((s) => s.id === sceneId) ?? SCENES[0]
  const dressing = !play || play.step === 'dress'
  const closeUp = play?.mode === 'stage' && play.step === 'end' && play.result?.end === 'secret' && play.stage.secret.near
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
    const timer = setTimeout(() => setCaption(null), SETS[caption.item.id] ? 6000 : 3000)
    return () => clearTimeout(timer)
  }, [caption])
  useEffect(() => {
    if (chosen && !w.stored) say(text().notStored)
  }, [chosen, w.stored, say])
  useEffect(() => {
    const esc = (e: KeyboardEvent) => e.key === 'Escape' && (setBook(false), setPhoto(null), setGuide(false), setMap(null), setBrief(null))
    addEventListener('keydown', esc)
    return () => removeEventListener('keydown', esc)
  }, [])

  const wearItem = (id: string) => {
    const item = ITEM.get(id)!
    const takingOff = w.outfit[item.slot] === id && !REQUIRED.includes(item.slot)
    setCaption(takingOff ? null : { item, key: Date.now() })
    w.toggle(id)
  }
  /** Everything that was designed to go with a dress, its scene and its effect included. */
  const wearSet = (dress: string) => {
    const { scene, effect } = SETS[dress]
    w.wear(wholeSet(dress)!, scene, effect ? [effect] : [])
    setCaption(null)
  }
  // Once the first look is on screen, quietly download the rest so every tap answers at once.
  useEffect(() => {
    if (!ready || !chosen) return
    let live = true
    const run = async () => {
      for (const src of ITEMS.flatMap((i) => [...i.layers, ...(i.alt ?? [])].map((l) => l.src))) {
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
    w.saveLook({ outfit: w.outfit, scene: w.scene, effects: w.effects, image: lookThumb(fig) })
    stage.current?.celebrate()
    say(t.saved)
  }
  const snap = async () => {
    const fig = stage.current?.snapshot()
    if (!fig || !scene || busy) return
    setBusy(true)
    try {
      const blob = await takePhoto(fig, scene.src, title, stage.current?.effects)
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
  const share = () => {
    if (!photo) return
    const files = [new File([photo.blob], photo.name, { type: 'image/png' })]
    navigator.share({ files }).catch((err: Error) => { if (err.name !== 'AbortError') say(t.shareFailed) })
  }
  const canShare = !!photo?.card && !!navigator.canShare?.({ files: [new File([photo.blob], photo.name, { type: 'image/png' })] })

  const enter = (next: Play) => { setMap(null); setBrief(null); setToast(null); setCaption(null); setOpen(false); setPlay(next) }
  const leave = () => { setPlay(null); setOpen(false); setToast(null); setCaption(null) }
  const submit = () => {
    if (!play) return
    const fig = stage.current?.snapshot()
    setCaption(null)
    setToast(null)
    setOpen(false)
    if (play.mode === 'daily') {
      const s = scoreDaily(w.outfit, play.day)
      const record = s.total > (progress.daily[play.day.date] ?? 100)
      progress.finishDaily(play.day.date, s.total)
      setPlay({ ...play, step: 'verdict', result: { score: s, record } })
      if (s.grade === 'S') stage.current?.celebrate()
      return
    }
    const { stage: at } = play
    const s = score(w.outfit, at.theme, at.rules), secret = at.secret.when(w.outfit)
    const end: End = secret ? 'secret' : s.grade === 'S' ? 'best' : s.grade === 'C' ? 'miss' : 'good'
    const result = { score: s, end, fresh: secret && !progress.secrets[at.id], record: s.total > (progress.best[at.id] ?? 100) }
    progress.finish(at.id, s.total, secret && fig ? lookThumb(fig, 360) : undefined)
    setPlay({ ...play, step: 'end', result })
    if (secret || s.grade === 'S') stage.current?.celebrate()
  }
  const makeCard = async () => {
    const fig = stage.current?.snapshot()
    if (!fig || !scene || busy || play?.mode !== 'daily' || !play.result) return
    setBusy(true)
    try {
      const blob = await dailyCard(fig, scene.src, play.day, play.result.score, lang, stage.current?.effects)
      setPhoto({ url: URL.createObjectURL(blob), name: t.cardFile(dateLabel(play.day.date, lang)), blob, card: true })
    } catch (e) {
      say((e as Error).message)
    } finally {
      setBusy(false)
    }
  }
  const nextStage = play?.mode === 'stage' ? STAGES[STAGES.indexOf(play.stage) + 1] : undefined

  const install = () => {
    if (way === 'prompt') void promptInstall()
    else { hideInstallHint(); setBook(false); setGuide(true) }
  }
  const closePhoto = () => { if (photo) URL.revokeObjectURL(photo.url); setPhoto(null) }

  return (
    <main className={`game ${open || play?.step === 'verdict' ? 'drawer-open' : ''} ${play?.step === 'verdict' ? 'is-judged' : ''} ${ready ? 'is-ready' : ''} ${(near && dressing) || closeUp ? 'is-near' : ''} ${play ? 'is-playing' : ''}`}>
      <div className="surround" style={{ backgroundImage: `url(${scene?.src})` }} aria-hidden="true" />
      <div className="phone">
        <div className="scenes" aria-hidden="true">
          {SCENES.map((s) => <div key={s.id} className={`scene ${s.id === scene?.id ? 'on' : ''}`} style={{ backgroundImage: `url(${s.src})` }} />)}
          <div className="scene-light" />
        </div>
        <Stage outfit={w.outfit} snow={scene.id === 'scene_snow'} effects={w.effects} handle={stage} onReady={onReady} onError={onError} />

        {!chosen ? <Welcome /> : <>
        {!play && <><header className="top">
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

        {ready && way && !hinted && !open && !caption && <InstallHint onInstall={install} onClose={hideInstallHint} />}

        <nav className="actions" aria-label={t.actions}>
          <button className="action" onClick={save}><span className="round"><IconSave /></span>{t.save}</button>
          <button className="action" onClick={w.shuffle}><span className="round"><IconShuffle /></span>{t.shuffle}</button>
          <button className="action" onClick={w.reset}><span className="round"><IconReset /></span>{t.reset}</button>
          <button className="action" onClick={snap} disabled={busy}><span className="round"><IconCamera /></span>{t.photo}</button>
        </nav>
        <nav className="actions modes" aria-label={t.modes}>
          <button className="action" onClick={() => { setToast(null); setMap('stages') }}><span className="round"><IconStory /></span>{t.story}</button>
          <button className="action" onClick={() => { setToast(null); setBrief(dailyFor(dayKey())) }}><span className="round"><IconDaily />{progress.daily[dayKey()] === undefined && <i className="dot" />}</span>{t.dailyShort}</button>
        </nav></>}

        {play?.step === 'dress' && <>
          {play.mode === 'stage'
            ? <Goal title={play.stage.title[lang]} theme={play.stage.theme} rules={play.stage.rules} outfit={w.outfit} />
            : <Goal title={play.day.title[lang]} theme={play.day.theme} rules={[play.day.limit]} outfit={w.outfit} />}
          <nav className="actions" aria-label={t.actions}>
            <button className="action" onClick={leave}><span className="round"><IconClose /></span>{t.exit}</button>
            {play.mode === 'stage' && <button className="action" onClick={() => { setOpen(false); setPlay({ ...play, step: 'reread' }) }}><span className="round"><IconLetter /></span>{t.reread}</button>}
            <button className="action" onClick={w.reset}><span className="round"><IconReset /></span>{t.reset}</button>
          </nav>
          <button className="gold-btn go" onClick={submit}>{play.mode === 'stage' ? t.go : t.submit}</button>
        </>}

        {play?.mode === 'stage' && (play.step === 'intro' || play.step === 'reread') && (
          <Talk key={play.stage.id + play.step} lines={play.stage.intro} lead={play.stage.chapter.lead} label={`${play.stage.chapter.title[lang]} · ${t.stageNo(play.stage.step)}`} title={play.stage.title[lang]}
            onDone={() => setPlay({ ...play, step: 'dress' })} />
        )}
        {play?.mode === 'stage' && play.step === 'end' && play.result && (
          <Talk key={play.stage.id + 'end'} lines={play.stage[play.result.end].lines} lead={play.stage.chapter.lead} secret={play.result.end === 'secret'}
            label={play.result.end === 'secret' ? t.secretEnding : t.ending} title={play.stage[play.result.end].title[lang]} onDone={() => setPlay({ ...play, step: 'verdict' })} />
        )}
        {play?.mode === 'stage' && play.step === 'verdict' && play.result && (() => {
          const { score: s, end, fresh, record } = play.result
          const ahead = nextStage && nextStage.chapter === play.stage.chapter && isOpen(progress, STAGES.indexOf(nextStage)) ? nextStage : undefined
          const good = s.total >= PASS || end === 'secret'
          return (
            <Verdict score={s} record={record} label={end === 'secret' ? t.secretEnding : t.ending} title={play.stage[end].title[lang]}
              extra={end === 'secret'
                ? <button className="found" onClick={() => { leave(); setMap('secrets') }}>{fresh ? t.secretNew : t.secretFound}</button>
                : !progress.secrets[play.stage.id] && <p className="whisper">{t.secretHint}{play.stage.secret.clue[lang]}</p>}>
              {good && ahead ? <button className="gold-btn" onClick={() => enter({ mode: 'stage', stage: ahead, step: 'intro' })}>{t.nextStage}</button>
                : good ? <button className="gold-btn" onClick={() => { leave(); setMap('stages') }}>{t.toMap}</button> : null}
              <button className={good ? 'line-btn' : 'gold-btn'} onClick={() => setPlay({ ...play, step: 'dress', result: undefined })}>{t.retry}</button>
              {!(good && !ahead) && <button className="line-btn" onClick={() => { leave(); setMap('stages') }}>{t.toMap}</button>}
            </Verdict>
          )
        })()}
        {play?.mode === 'daily' && play.step === 'verdict' && play.result && (
          <Verdict score={play.result.score} record={play.result.record} label={`${t.daily} · ${dateLabel(play.day.date, lang)}`} title={play.day.title[lang]}
            note={play.day.limit.ok(w.outfit) ? undefined : t.limitBroken}>
            <button className="gold-btn" onClick={makeCard} disabled={busy}>{t.makeCard}</button>
            <button className="line-btn" onClick={() => setPlay({ ...play, step: 'dress', result: undefined })}>{t.retry}</button>
            <button className="line-btn" onClick={leave}>{t.exit}</button>
          </Verdict>
        )}

        <Wardrobe outfit={w.outfit} scene={w.scene} effects={w.effects} open={open} onOpen={setOpen} onItem={wearItem} onScene={w.setScene} onEffect={w.toggleEffect} playing={!!play} stowed={!dressing} onNear={setNear} />
        </>}

        {caption && (
          <div className={`caption ${!play && SETS[caption.item.id] ? 'has-set' : ''}`} key={caption.key} data-stars={caption.item.stars} aria-live="polite">
            <b>{caption.item.name[lang]}</b>
            {play ? <span className="tags">{tagsOf(caption.item.id).map((x) => <i key={x}>{TAGS[x][lang]}</i>)}</span> : <span>{caption.item.note[lang]}</span>}
            {!play && SETS[caption.item.id] && <button className="set-btn" onClick={() => wearSet(caption.item.id)}>{t.wholeSet}</button>}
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
                    <button className="look-wear" onClick={() => { w.wear(l.outfit, l.scene, l.effects); setBook(false) }} aria-label={t.wear(nameOf(l.outfit, lang))}>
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
        {map && <Story progress={progress} tab={map} onTab={setMap} onClose={() => setMap(null)} onPlay={(s) => enter({ mode: 'stage', stage: s, step: 'intro' })} />}
        {brief && <DailyBrief day={brief} progress={progress} onClose={() => setBrief(null)} onStart={() => enter({ mode: 'daily', day: brief, step: 'dress' })} />}
        {guide && way && way !== 'prompt' && <InstallGuide way={way} onClose={() => setGuide(false)} />}
        {photo && (
          <div className="sheet photo" role="dialog" aria-modal="true" aria-label={photo.card ? t.cardOf : t.portrait}>
            <img src={photo.url} alt={photo.card ? t.cardOf : t.portraitOf(title)} />
            <div className="photo-row">
              <a className="gold-btn" href={photo.url} download={photo.name} onClick={savePhoto}><IconDownload />{photo.card ? t.saveCard : t.savePhoto}</a>
              {canShare && !isIOS && <button className="ghost-btn" onClick={share}><IconShare />{t.share}</button>}
              <button className="ghost-btn" onClick={closePhoto}>{photo.card ? t.goBack : t.keepStyling}</button>
            </div>
          </div>
        )}
        {toast && <div className="toast" role="status" key={toast.key}>{toast.text}</div>}
        <div className="curtain" aria-hidden="true"><span>{t.title}{!chosen && <small lang="en">{TEXT.en.title}</small>}</span></div>
      </div>
    </main>
  )
}
