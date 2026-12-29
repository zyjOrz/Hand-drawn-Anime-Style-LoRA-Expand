import { useEffect, useMemo, useState } from 'react'
import { LEADS, type Lead, type Line } from '../data/story'
import { useLang, useText } from '../i18n'

export const Portrait = ({ lead }: { lead: Lead }) => <img className="portrait" src={`./assets/story/${lead}.webp`} alt="" draggable={false} />

const calm = () => matchMedia('(prefers-reduced-motion: reduce)').matches

/** A scene told line by line below her. One tap finishes the line, the next moves on. */
export function Talk({ lines, lead, label, title, secret, onDone }: { lines: Line[]; lead: Lead; label: string; title: string; secret?: boolean; onDone: () => void }) {
  const t = useText()
  const lang = useLang()
  const [at, setAt] = useState(0)
  const [shown, setShown] = useState(0)
  const line = lines[at]
  const chars = useMemo(() => [...line.text[lang]], [line, lang])
  const full = shown >= chars.length

  useEffect(() => {
    if (calm()) { setShown(chars.length); return }
    setShown(0)
    const timer = setInterval(() => setShown((n) => (n >= chars.length ? (clearInterval(timer), n) : n + 1)), lang === 'zh' ? 34 : 17)
    return () => clearInterval(timer)
  }, [chars, lang])

  const tap = () => {
    if (!full) setShown(chars.length)
    else if (at < lines.length - 1) setAt(at + 1)
    else onDone()
  }
  return (
    <div className={`talk ${secret ? 'is-secret' : ''}`} role="dialog" aria-modal="true" aria-label={title}>
      <button className="talk-tap" onClick={tap} aria-label={t.next} autoFocus />
      <button className="talk-skip" onClick={onDone}>{t.skip}</button>
      <div className="talk-title"><small>{label}</small><b>{title}</b></div>
      <div className={`talk-box by-${line.by}`} key={at}>
        {line.by === 'he' && <span className="talk-who"><Portrait lead={lead} /><b>{LEADS[lead][lang]}</b></span>}
        <p aria-live="polite" aria-label={line.text[lang]}>
          {chars.slice(0, shown).join('')}<span className="unsaid">{chars.slice(shown).join('')}</span>
        </p>
        <i className={`talk-more ${full ? 'on' : ''}`} />
      </div>
      <div className="talk-dots" aria-hidden="true">{lines.map((_, i) => <i key={i} className={i <= at ? 'on' : ''} />)}</div>
    </div>
  )
}
