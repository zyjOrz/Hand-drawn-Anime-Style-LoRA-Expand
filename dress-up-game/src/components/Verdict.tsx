import { useEffect, useState, type ReactNode } from 'react'
import { MAX, type Part, type Score } from '../data/style'
import { useText } from '../i18n'

/** Score sheet: the stamp, four bars and one thing to try next. */
export function Verdict({ score, label, title, note, extra, record, children }: { score: Score; label: string; title: string; note?: string; extra?: ReactNode; record?: boolean; children: ReactNode }) {
  const t = useText()
  const [n, setN] = useState(0)
  useEffect(() => {
    let raf = 0
    const t0 = performance.now()
    const step = (now: number) => {
      const k = Math.min((now - t0) / 900, 1)
      setN(Math.round(score.total * (1 - (1 - k) ** 3)))
      if (k < 1) raf = requestAnimationFrame(step)
    }
    raf = requestAnimationFrame(step)
    // A page in the background gets no frames; the number must still be right.
    const end = setTimeout(() => setN(score.total), 1100)
    return () => { cancelAnimationFrame(raf); clearTimeout(end) }
  }, [score])
  const tip = score.tip.kind === 'piece' ? t.tipPiece(t[score.tip.slot]) : t.tips[score.tip.kind]
  return (
    <section className={`verdict grade-${score.grade}`} role="dialog" aria-modal="true" aria-label={title}>
      <div className="stamp" aria-hidden="true"><b>{score.grade}</b></div>
      <div className="verdict-head">
        <small>{label}</small>
        <h2>{title}</h2>
        <p className="points" aria-label={`${score.total} ${t.points}, ${score.grade}`}><b>{n}</b>{t.points}{record && <em>{t.newBest}</em>}</p>
      </div>
      <dl className="bars">
        {(Object.keys(MAX) as Part[]).map((k) => (
          <div key={k}><dt>{t.parts[k]}</dt><dd><i style={{ width: `${(score.parts[k] / MAX[k]) * 100}%` }} /></dd><dd className="num">{score.parts[k]}<small>/{MAX[k]}</small></dd></div>
        ))}
      </dl>
      <p className="tip">{note ?? tip}</p>
      {extra}
      <div className="verdict-row">{children}</div>
    </section>
  )
}
