import { useState } from 'react'
import { SCENES } from '../data/items'
import { CHAPTERS, LEADS, STAGES, type FullStage } from '../data/story'
import { gradeOf } from '../data/style'
import { useLang, useText } from '../i18n'
import { isOpen, type Progress } from '../state/useProgress'
import { Tags } from './Goal'
import { Portrait } from './Talk'
import { IconClose, IconGem, IconLock } from './icons'

export type StoryTab = 'stages' | 'secrets'
const sceneOf = (id: string) => SCENES.find((s) => s.id === id)!

export function Story({ progress, tab, onTab, onPlay, onClose }: { progress: Progress; tab: StoryTab; onTab: (t: StoryTab) => void; onPlay: (s: FullStage) => void; onClose: () => void }) {
  const t = useText()
  const lang = useLang()
  const [look, setLook] = useState<FullStage | null>(null)
  const found = STAGES.filter((s) => progress.secrets[s.id]).length

  return (
    <div className="sheet story" role="dialog" aria-modal="true" aria-label={t.story}>
      <div className="sheet-head"><h2>{t.story}</h2><button className="round" onClick={onClose} aria-label={t.close}><IconClose /></button></div>
      <div className="switch" role="tablist">
        <button role="tab" aria-selected={tab === 'stages'} onClick={() => onTab('stages')}>{t.stagesTab}</button>
        <button role="tab" aria-selected={tab === 'secrets'} onClick={() => onTab('secrets')}>{t.secretsTab}<span>{found}/{STAGES.length}</span></button>
      </div>
      {tab === 'stages' ? (
        <div className="chapters">
          {CHAPTERS.map((c) => (
            <section key={c.id} className="chapter">
              <header style={{ backgroundImage: `url(${sceneOf(c.scene).src})` }}>
                <Portrait lead={c.lead} />
                <div><h3>{c.title[lang]}</h3><p>{LEADS[c.lead][lang]}</p></div>
              </header>
              {STAGES.map((s, i) => {
                if (s.chapter !== c) return null
                const open = isOpen(progress, i), best = progress.best[s.id]
                return (
                  <button key={s.id} className="stage" disabled={!open} onClick={() => onPlay(s)}>
                    <span className={`medal ${best === undefined ? '' : `grade-${gradeOf(best)}`}`}>{!open ? <IconLock /> : best === undefined ? s.step + 1 : gradeOf(best)}</span>
                    <span className="stage-text"><b>{s.title[lang]}</b>{open ? <Tags theme={s.theme} /> : <small>{t.locked}</small>}</span>
                    {best !== undefined && <span className="stage-best">{best}</span>}
                    <span className={`gem ${progress.secrets[s.id] ? 'on' : ''}`} aria-label={progress.secrets[s.id] ? t.secretFound : undefined}><IconGem /></span>
                  </button>
                )
              })}
            </section>
          ))}
        </div>
      ) : (
        <div className="secrets">
          <p>{t.secretsNote}</p>
          {CHAPTERS.map((c) => (
            <section key={c.id}>
              <h3>{c.title[lang]}</h3>
              <div className="secret-row">
                {STAGES.map((s) => {
                  if (s.chapter !== c) return null
                  const mine = progress.secrets[s.id]
                  return (
                    <button key={s.id} className={`secret ${mine ? 'on' : ''}`} onClick={() => setLook(s)}>
                      <span className="secret-art" style={{ backgroundImage: `url(${sceneOf(c.scene).thumb})` }}>{mine ? <img src={mine.image} alt="" /> : <i>?</i>}</span>
                      <b>{mine ? s.secret.title[lang] : t.stageNo(s.step)}</b>
                    </button>
                  )
                })}
              </div>
            </section>
          ))}
        </div>
      )}
      {look && <Memory stage={look} progress={progress} onPlay={() => onPlay(look)} onClose={() => setLook(null)} />}
    </div>
  )
}

/** One page of the album: the whole hidden scene once found, only its clue before that. */
function Memory({ stage, progress, onPlay, onClose }: { stage: FullStage; progress: Progress; onPlay: () => void; onClose: () => void }) {
  const t = useText()
  const lang = useLang()
  const mine = progress.secrets[stage.id]
  const open = isOpen(progress, STAGES.indexOf(stage))
  return (
    <div className="memory" role="dialog" aria-modal="true" aria-label={mine ? stage.secret.title[lang] : t.clue} onClick={(e) => e.target === e.currentTarget && onClose()}>
      <article>
        <button className="round" onClick={onClose} aria-label={t.close}><IconClose /></button>
        {mine && <div className="memory-art" style={{ backgroundImage: `url(${sceneOf(stage.chapter.scene).src})` }}><img src={mine.image} alt="" /></div>}
        <small>{stage.chapter.title[lang]} · {stage.title[lang]}</small>
        <h3>{mine ? stage.secret.title[lang] : t.clue}</h3>
        {mine ? stage.secret.lines.map((l) => <p key={l.text.en} className={`by-${l.by}`}>{l.text[lang]}</p>) : <p className="clue">{open ? stage.secret.clue[lang] : t.clueLater}</p>}
        {open && !mine && <button className="gold-btn" onClick={onPlay}>{t.playStage}</button>}
      </article>
    </div>
  )
}
