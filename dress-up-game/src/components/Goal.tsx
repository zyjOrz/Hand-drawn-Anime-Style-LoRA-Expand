import type { Outfit } from '../data/items'
import { TAGS, type Rule, type Theme } from '../data/style'
import { useLang, useText } from '../i18n'
import { IconCheck } from './icons'

export const Tags = ({ theme }: { theme: Theme }) => {
  const lang = useLang()
  return <span className="tags">{theme.map((x) => <i key={x}>{TAGS[x][lang]}</i>)}</span>
}

/** What this stage asks for, ticked off live while she gets dressed. */
export function Goal({ title, theme, rules, outfit }: { title: string; theme: Theme; rules: Rule[]; outfit: Outfit }) {
  const t = useText()
  const lang = useLang()
  return (
    <section className="goal" aria-label={t.wants}>
      <h2>{title}</h2>
      <Tags theme={theme} />
      <ul>
        {rules.map((r) => {
          const ok = r.ok(outfit)
          return <li key={r.label.en} className={ok ? 'ok' : ''}><i aria-label={ok ? t.done : undefined}>{ok && <IconCheck />}</i>{r.label[lang]}</li>
        })}
      </ul>
    </section>
  )
}
