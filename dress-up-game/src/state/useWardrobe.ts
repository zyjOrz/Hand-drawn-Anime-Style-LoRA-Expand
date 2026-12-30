import { useCallback, useEffect, useState } from 'react'
import { DEFAULT_OUTFIT, DEFAULT_SCENE, ITEM, ITEMS, REQUIRED, SCENES, type Outfit, type Slot } from '../data/items'
import { EFFECT_IDS, type EffectId } from '../engine/effects'

/** `name` is what the player called it; without one it goes by the name of its dress. */
export interface Look { id: string; name?: string; outfit: Outfit; scene: string; effects?: EffectId[]; image: string }
const KEY = 'moonlit-atelier/v1'
const MAX_LOOKS = 12

interface Saved { outfit: Outfit; scene: string; effects: EffectId[]; looks: Look[] }
const known = (list?: EffectId[]) => EFFECT_IDS.filter((e) => list?.includes(e))
const clean = (o: Outfit): Outfit => {
  const out = Object.fromEntries(Object.entries(o).filter(([s, id]) => id && ITEM.get(id)?.slot === s)) as Outfit
  return { ...out, hair: out.hair ?? DEFAULT_OUTFIT.hair, makeup: out.makeup ?? DEFAULT_OUTFIT.makeup }
}
function load(): Saved {
  const base: Saved = { outfit: clean(DEFAULT_OUTFIT), scene: DEFAULT_SCENE, effects: [], looks: [] }
  try {
    const s = JSON.parse(localStorage.getItem(KEY) ?? 'null') as Saved | null
    if (!s) return base
    return {
      outfit: clean(s.outfit ?? {}),
      scene: SCENES.some((x) => x.id === s.scene) ? s.scene : base.scene,
      effects: known(s.effects),
      looks: (s.looks ?? []).map((l) => ({ ...l, outfit: clean(l.outfit) })),
    }
  } catch {
    return base
  }
}
const pick = <T,>(a: T[]) => a[Math.floor(Math.random() * a.length)]

export function useWardrobe() {
  const [state, setState] = useState(load)
  const [stored, setStored] = useState(true)
  useEffect(() => {
    try {
      localStorage.setItem(KEY, JSON.stringify(state))
      setStored(true)
    } catch {
      setStored(false)
    }
  }, [state])

  const toggle = useCallback((id: string) => {
    const it = ITEM.get(id)
    if (!it) return
    setState((s) => {
      const outfit = { ...s.outfit }
      if (outfit[it.slot] !== id) outfit[it.slot] = id
      else if (!REQUIRED.includes(it.slot)) delete outfit[it.slot]
      return { ...s, outfit }
    })
  }, [])
  const setScene = useCallback((scene: string) => setState((s) => ({ ...s, scene })), [])
  const wear = useCallback((outfit: Outfit, scene?: string, effects?: EffectId[]) => setState((s) => ({ ...s, outfit: clean(outfit), scene: scene ?? s.scene, effects: effects ? known(effects) : s.effects })), [])
  const toggleEffect = useCallback((id: EffectId) => setState((s) => ({ ...s, effects: s.effects.includes(id) ? s.effects.filter((e) => e !== id) : known([...s.effects, id]) })), [])
  const reset = useCallback(() => setState((s) => ({ ...s, outfit: clean(DEFAULT_OUTFIT) })), [])
  const shuffle = useCallback(() => {
    setState((s) => {
      const of = (slot: Slot) => ITEMS.filter((i) => i.slot === slot)
      const outfit: Outfit = {}
      for (const slot of ['hair', 'makeup', 'dress', 'shoes'] as const) {
        // Never land on the same main piece twice in a row.
        const pool = of(slot).filter((i) => i.id !== s.outfit[slot])
        outfit[slot] = pick(pool.length ? pool : of(slot))?.id
      }
      const odds: [Slot, number][] = [['head', 0.8], ['ears', 0.75], ['neck', 0.6], ['hand', 0.45], ['back', 0.24], ['clip', 0.25], ['brow', 0.28], ['mask', 0.14], ['elf', 0.1], ['legs', 0.24]]
      for (const [slot, p] of odds) if (of(slot).length && Math.random() < p) outfit[slot] = pick(of(slot)).id
      return { ...s, outfit: clean(outfit) }
    })
  }, [])
  const saveLook = useCallback((look: Omit<Look, 'id'>) => setState((s) => ({ ...s, looks: [{ ...look, id: String(Date.now()) }, ...s.looks].slice(0, MAX_LOOKS) })), [])
  const removeLook = useCallback((id: string) => setState((s) => ({ ...s, looks: s.looks.filter((l) => l.id !== id) })), [])
  const renameLook = useCallback((id: string, name: string) => setState((s) => ({ ...s, looks: s.looks.map((l) => (l.id === id ? { ...l, name: name || undefined } : l)) })), [])
  return { ...state, stored, toggle, toggleEffect, setScene, wear, reset, shuffle, saveLook, renameLook, removeLook }
}
