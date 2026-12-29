import { useCallback, useEffect, useState } from 'react'
import { STAGES } from '../data/story'
import { PASS } from '../data/style'

export interface Progress {
  /** best score per stage */
  best: Record<string, number>
  /** hidden endings found, with a little portrait of what she wore */
  secrets: Record<string, { at: string; image: string }>
  /** best score per day */
  daily: Record<string, number>
}
const KEY = 'moonlit-atelier/story'
const DAYS = 120
const EMPTY: Progress = { best: {}, secrets: {}, daily: {} }

function load(): Progress {
  try {
    const s = JSON.parse(localStorage.getItem(KEY) ?? 'null') as Partial<Progress> | null
    return { best: s?.best ?? {}, secrets: s?.secrets ?? {}, daily: s?.daily ?? {} }
  } catch {
    return EMPTY
  }
}

export function useProgress() {
  const [p, setP] = useState(load)
  useEffect(() => {
    try { localStorage.setItem(KEY, JSON.stringify(p)) } catch { /* the wardrobe already tells her that storage is off */ }
  }, [p])
  const finish = useCallback((id: string, score: number, secretImage?: string) => setP((s) => ({
    ...s,
    best: { ...s.best, [id]: Math.max(score, s.best[id] ?? 0) },
    secrets: secretImage && !s.secrets[id] ? { ...s.secrets, [id]: { at: new Date().toISOString(), image: secretImage } } : s.secrets,
  })), [])
  const finishDaily = useCallback((date: string, score: number) => setP((s) => {
    const daily = { ...s.daily, [date]: Math.max(score, s.daily[date] ?? 0) }
    for (const old of Object.keys(daily).sort().slice(0, -DAYS)) delete daily[old]
    return { ...s, daily }
  }), [])
  return { ...p, finish, finishDaily }
}

/** The first stage of every chapter is open; the next one opens with a B or with the hidden ending. */
export const isOpen = (p: Progress, i: number) => {
  const s = STAGES[i]
  if (s.step === 0) return true
  const before = STAGES[i - 1]
  return (p.best[before.id] ?? 0) >= PASS || !!p.secrets[before.id]
}
