import { SCENES } from '../data/items'
import { dateLabel, streak, type Daily } from '../data/daily'
import { gradeOf } from '../data/style'
import { useLang, useText } from '../i18n'
import type { Progress } from '../state/useProgress'
import { Tags } from './Goal'
import { IconClose } from './icons'

export function DailyBrief({ day, progress, onStart, onClose }: { day: Daily; progress: Progress; onStart: () => void; onClose: () => void }) {
  const t = useText()
  const lang = useLang()
  const best = progress.daily[day.date]
  const all = Object.values(progress.daily)
  return (
    <div className="sheet daily" role="dialog" aria-modal="true" aria-label={t.daily} style={{ backgroundImage: `linear-gradient(#2b1938b3, #2b193840 45%, #2b1938d9), url(${SCENES.find((s) => s.id === day.scene)?.src})` }}>
      <div className="sheet-head"><h2>{t.daily}</h2><button className="round" onClick={onClose} aria-label={t.close}><IconClose /></button></div>
      <article className="ticket">
        <time dateTime={day.date}>{dateLabel(day.date, lang)}</time>
        <h3>{day.title[lang]}</h3>
        <Tags theme={day.theme} />
        <p className="ticket-limit"><small>{t.limit}</small>{day.limit.label[lang]}</p>
        <dl>
          <div><dt>{t.todayBest}</dt><dd>{best === undefined ? '–' : <>{best}<small>{gradeOf(best)}</small></>}</dd></div>
          <div><dt>{t.streak}</dt><dd>{t.days(streak(progress.daily, day.date))}</dd></div>
          <div><dt>{t.allBest}</dt><dd>{all.length ? Math.max(...all) : '–'}</dd></div>
        </dl>
        <button className="gold-btn" onClick={onStart}>{t.start}</button>
        <small className="ticket-foot">{t.tomorrow}</small>
      </article>
    </div>
  )
}
