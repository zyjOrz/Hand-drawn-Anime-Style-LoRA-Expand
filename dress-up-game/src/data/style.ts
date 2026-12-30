import type { Words } from '../i18n'
import type { Outfit, Slot } from './items'

/** What a piece says about the wearer. Star ratings never enter the score, only these do. */
export type Tag = 'sweet' | 'elegant' | 'classical' | 'dreamy' | 'romantic' | 'regal' | 'fresh' | 'mystic' | 'modern'
export type Hue = 'red' | 'pink' | 'gold' | 'green' | 'blue' | 'purple' | 'white' | 'black'

export const TAGS: Record<Tag, Words> = {
  sweet: { zh: '甜美', en: 'Sweet' },
  elegant: { zh: '优雅', en: 'Elegant' },
  classical: { zh: '古典', en: 'Classical' },
  dreamy: { zh: '梦幻', en: 'Dreamy' },
  romantic: { zh: '浪漫', en: 'Romantic' },
  regal: { zh: '华贵', en: 'Regal' },
  fresh: { zh: '清新', en: 'Fresh' },
  mystic: { zh: '神秘', en: 'Mystic' },
  modern: { zh: '摩登', en: 'Modern' },
}

export interface Style { tags: Partial<Record<Tag, 1 | 2 | 3>>; hue: Hue | null }
const s = (hue: Hue | null, tags: Style['tags']): Style => ({ hue, tags })

const STYLE: Record<string, Style> = {
  hair_raven: s('black', { elegant: 3, classical: 2, mystic: 1, modern: 1 }),
  hair_silver: s('white', { mystic: 3, dreamy: 2, elegant: 2 }),
  hair_rose: s('pink', { romantic: 3, sweet: 2, modern: 1 }),
  hair_honey: s('gold', { fresh: 3, sweet: 2, modern: 1 }),
  hair_updo: s('black', { classical: 3, regal: 2 }),
  hair_violet: s('purple', { mystic: 2, regal: 2, romantic: 2, modern: 2 }),
  hair_lilac: s('purple', { dreamy: 3, sweet: 2, fresh: 2, modern: 2 }),

  hair_sakura: s('pink', { sweet: 3, dreamy: 2, fresh: 1 }),
  hair_sunny: s('gold', { elegant: 2, romantic: 3, modern: 2 }),
  hair_ice: s('blue', { dreamy: 3, mystic: 3 }),
  hair_hime: s('black', { classical: 3, elegant: 3 }),
  hair_latte: s('gold', { modern: 3, sweet: 3, fresh: 2 }),
  hair_wine: s('red', { romantic: 3, regal: 3, mystic: 1 }),
  hair_bunbun: s('white', { sweet: 3, fresh: 2, modern: 2 }),
  hair_ink: s('black', { classical: 2, elegant: 2, modern: 2, mystic: 1 }),
  hair_mint: s('green', { fresh: 3, dreamy: 2, sweet: 2 }),
  hair_frost: s('white', { romantic: 3, dreamy: 2, classical: 1 }),

  dress_peony: s('pink', { romantic: 3, dreamy: 2 }),
  dress_phoenix: s('red', { classical: 3, regal: 3 }),
  dress_midnight: s('blue', { mystic: 3, elegant: 2 }),
  dress_jade: s('green', { classical: 3, fresh: 2 }),
  dress_lavender: s('purple', { dreamy: 3, romantic: 2, mystic: 1 }),
  dress_swan: s('white', { elegant: 3, dreamy: 1 }),
  dress_gold: s('gold', { regal: 3, elegant: 2, romantic: 1 }),
  dress_tea: s('white', { sweet: 3, fresh: 3 }),
  dress_coat: s('gold', { modern: 3, elegant: 2, romantic: 2 }),
  dress_plaid: s('red', { modern: 3, sweet: 3, fresh: 1 }),
  dress_tweed: s('black', { modern: 3, elegant: 3, regal: 1 }),

  dress_angel: s('white', { dreamy: 3, romantic: 2, elegant: 1 }),
  dress_demon: s('black', { mystic: 3, romantic: 2, regal: 2 }),
  dress_mage: s('purple', { mystic: 3, dreamy: 2, classical: 1 }),
  dress_egypt: s('gold', { regal: 3, mystic: 2, classical: 1 }),
  dress_greek: s('white', { elegant: 3, classical: 2, fresh: 1 }),
  dress_jk: s('blue', { modern: 3, fresh: 2, sweet: 2 }),
  dress_sailor: s('blue', { modern: 2, fresh: 3, sweet: 2 }),

  dress_bride: s('white', { romantic: 3, elegant: 3, regal: 1 }),
  dress_blackswan: s('black', { elegant: 3, mystic: 3 }),
  dress_mermaid: s('green', { dreamy: 3, mystic: 2, regal: 1 }),
  dress_kitsune: s('red', { mystic: 3, classical: 3 }),
  dress_moonfairy: s('blue', { dreamy: 3, classical: 3, mystic: 2 }),
  dress_sakura: s('pink', { classical: 3, sweet: 2, fresh: 2 }),
  dress_parfait: s('pink', { sweet: 3, dreamy: 2, romantic: 1 }),
  dress_vampire: s('purple', { mystic: 3, regal: 3 }),
  dress_forest: s('green', { fresh: 3, dreamy: 3 }),
  dress_dancer: s('red', { regal: 3, romantic: 2, mystic: 1 }),
  dress_idol: s('pink', { modern: 3, sweet: 2, dreamy: 1 }),
  dress_rainy: s('blue', { fresh: 3, romantic: 2, modern: 2 }),

  shoes_glass: s('white', { elegant: 3, dreamy: 2 }),
  shoes_rose: s('pink', { romantic: 3, sweet: 3 }),
  shoes_phoenix: s('red', { classical: 3, regal: 1 }),
  shoes_midnight: s('blue', { mystic: 3, dreamy: 1 }),
  shoes_gold: s('gold', { regal: 2, fresh: 3 }),
  shoes_boots: s('black', { modern: 3, elegant: 2, mystic: 1 }),

  shoes_loafer: s('blue', { modern: 3, fresh: 2, sweet: 2 }),
  shoes_sandal: s('gold', { classical: 2, regal: 2, mystic: 2 }),

  makeup_natural: s(null, { fresh: 3, sweet: 2, elegant: 1, modern: 2 }),
  makeup_teal: s('green', { dreamy: 2, mystic: 2, fresh: 2 }),
  makeup_violet: s('purple', { dreamy: 3, mystic: 2, romantic: 1 }),
  makeup_red: s('red', { regal: 3, romantic: 3, classical: 2, modern: 1 }),

  makeup_smile: s('pink', { sweet: 3, fresh: 3, romantic: 1 }),
  makeup_wink: s('green', { sweet: 3, modern: 3, fresh: 1 }),
  makeup_shy: s('pink', { romantic: 3, sweet: 3 }),
  makeup_star: s('blue', { dreamy: 3, sweet: 2, modern: 1 }),
  makeup_pout: s('gold', { sweet: 3, modern: 2 }),
  makeup_tear: s('blue', { dreamy: 3, romantic: 2, classical: 2 }),
  makeup_cool: s('white', { elegant: 3, mystic: 2, modern: 2 }),
  makeup_devil: s('red', { mystic: 3, regal: 2, romantic: 1 }),

  makeup_hetero: s('blue', { dreamy: 3, mystic: 3 }),
  makeup_goldslit: s('gold', { mystic: 3, regal: 3 }),
  makeup_icemole: s('blue', { elegant: 3, dreamy: 2, mystic: 2, classical: 1 }),
  makeup_serene: s('pink', { elegant: 2, romantic: 2, classical: 3 }),
  makeup_heart: s('pink', { sweet: 3, romantic: 2, modern: 2 }),
  makeup_frost: s('white', { mystic: 3, elegant: 2, dreamy: 2 }),
  makeup_tipsy: s('red', { romantic: 3, sweet: 2, modern: 1 }),

  acc_tiara: s('white', { regal: 3, elegant: 3 }),
  acc_phoenixpin: s('gold', { classical: 3, regal: 3 }),
  acc_garland: s('pink', { fresh: 3, sweet: 2, romantic: 1 }),
  acc_butterfly: s('blue', { dreamy: 3, mystic: 2 }),
  acc_foxears: s('gold', { mystic: 3, sweet: 3 }),
  acc_catears: s('black', { sweet: 3, mystic: 2, modern: 1 }),
  acc_halo: s('gold', { dreamy: 3, elegant: 1, romantic: 1 }),
  acc_horns: s('black', { mystic: 3, regal: 1 }),
  acc_witchhat: s('purple', { mystic: 3, dreamy: 2 }),
  acc_laurel: s('gold', { classical: 3, elegant: 2, fresh: 1 }),
  acc_lotus: s('gold', { regal: 3, mystic: 2, classical: 1 }),
  acc_spring: s('pink', { sweet: 3, modern: 3 }),
  acc_clover: s('green', { fresh: 3, sweet: 2, modern: 2 }),
  acc_veil: s('white', { romantic: 3, elegant: 3 }),
  acc_crystal: s('blue', { regal: 3, dreamy: 2, mystic: 1 }),
  acc_antlers: s('gold', { fresh: 3, mystic: 2, dreamy: 1 }),
  acc_bunnyears: s('white', { sweet: 3, dreamy: 1, fresh: 1 }),
  acc_bigbow: s('red', { sweet: 3, romantic: 2, modern: 1 }),
  acc_moonbrow: s('gold', { classical: 3, mystic: 2, dreamy: 2 }),
  acc_huadian: s('red', { classical: 3, romantic: 2 }),
  acc_glasses: s('gold', { modern: 3, elegant: 3 }),
  acc_fairymask: s('purple', { mystic: 3, regal: 1, romantic: 2 }),
  acc_elfears: s(null, { fresh: 2, dreamy: 3, mystic: 1 }),
  acc_crossear: s('white', { mystic: 2, elegant: 2, modern: 2 }),
  acc_pearlear: s('white', { elegant: 3, sweet: 1, modern: 1 }),
  acc_jadeear: s('green', { classical: 3, fresh: 2 }),
  acc_sapphire: s('blue', { elegant: 2, mystic: 2, regal: 2 }),
  acc_choker: s('pink', { romantic: 3, sweet: 2, modern: 1 }),
  acc_scarf: s('red', { modern: 3, romantic: 2, sweet: 2 }),
  acc_fan: s('blue', { classical: 3, mystic: 2 }),
  acc_lantern: s('gold', { romantic: 2, classical: 2, dreamy: 1 }),
  acc_sword: s('blue', { regal: 3, elegant: 2, mystic: 1 }),
  acc_wand: s('pink', { dreamy: 3, sweet: 3 }),
  acc_staff: s('purple', { mystic: 3, dreamy: 1, classical: 1 }),
  acc_bouquet: s('pink', { romantic: 3, sweet: 2, fresh: 2 }),
  acc_book: s('purple', { mystic: 3, classical: 2, elegant: 1 }),
  acc_paperbrella: s('pink', { classical: 3, fresh: 2, romantic: 1 }),
  acc_clearbrella: s(null, { fresh: 3, modern: 3 }),
  acc_plush: s('white', { sweet: 3, modern: 1, fresh: 1 }),
  acc_mic: s('pink', { modern: 3, sweet: 2 }),
  acc_stockings: s('white', { elegant: 2, sweet: 2, romantic: 2 }),
  acc_ballet: s('pink', { elegant: 3, romantic: 2 }),
  acc_moonback: s('gold', { mystic: 3, regal: 3, dreamy: 2 }),
  acc_angelwings: s('white', { dreamy: 3, elegant: 2, romantic: 1 }),
  acc_demonwings: s('black', { mystic: 3, regal: 2 }),
  acc_wings: s('blue', { dreamy: 3, sweet: 1 }),
  acc_ninetails: s('white', { mystic: 3, dreamy: 2, regal: 2 }),
  acc_foxtail: s('white', { mystic: 3, sweet: 2, romantic: 1 }),
  acc_cattail: s('black', { sweet: 3, mystic: 2, modern: 1 }),
}

/** Letter clips come in three finishes, repeating through the alphabet the same way they were drawn. */
const CLIP: [Style['tags'], (Hue | null)][] = [[{ romantic: 2, sweet: 2 }, null], [{ elegant: 3, fresh: 1 }, 'white'], [{ regal: 2, mystic: 1 }, 'gold']]
const GEM: Hue[] = ['pink', 'blue', 'purple', 'green', 'red', 'blue', 'gold']
const clip = (id: string): Style => {
  const i = id.charCodeAt(5) - 97
  const [tags, hue] = CLIP[i % 3]
  return { tags, hue: hue ?? GEM[i % 7] }
}

export const styleOf = (id: string): Style => STYLE[id] ?? (id.startsWith('clip_') ? clip(id) : { tags: {}, hue: null })
/** The one or two words shown on a card, strongest first. */
export const tagsOf = (id: string): Tag[] =>
  (Object.entries(styleOf(id).tags) as [Tag, number][]).filter(([, n]) => n > 1).sort((a, b) => b[1] - a[1]).slice(0, 2).map(([t]) => t)

/** The first tag leads, the second supports it. */
export type Theme = [lead: Tag, second: Tag]
export const affinity = (id: string, [a, b]: Theme) => {
  const t = styleOf(id).tags
  return Math.min(1, ((t[a] ?? 0) + 0.8 * (t[b] ?? 0)) / 2.8)
}

/** One thing a stage asks for, checked live while she gets dressed. */
export interface Rule { label: Words; ok: (o: Outfit) => boolean }

export type Grade = 'S' | 'A' | 'B' | 'C'
export const PASS = 60
export const gradeOf = (n: number): Grade => (n >= 90 ? 'S' : n >= 76 ? 'A' : n >= PASS ? 'B' : 'C')

export type Part = 'style' | 'rules' | 'colour' | 'extras'
export const MAX: Record<Part, number> = { style: 50, rules: 24, colour: 14, extras: 12 }
export interface Score { total: number; grade: Grade; parts: Record<Part, number>; tip: Tip }
/** What to change first; the words live in i18n. */
export type Tip = { kind: 'perfect' | 'rule' | 'many' | 'extras' | 'colour' | 'bare' } | { kind: 'piece'; slot: Slot }

const CORE: [Slot, number][] = [['dress', 0.42], ['hair', 0.22], ['makeup', 0.2], ['shoes', 0.16]]
export const EXTRAS: Slot[] = ['head', 'clip', 'brow', 'mask', 'ears', 'elf', 'neck', 'hand', 'back', 'legs']
const LOUD: Hue[] = ['green', 'blue', 'purple']

export const extrasOf = (o: Outfit) => EXTRAS.flatMap((x) => o[x] ?? [])
export const huesOf = (o: Outfit) => new Set(Object.values(o).flatMap((id) => (id && styleOf(id).hue) || []))

export function score(o: Outfit, theme: Theme, rules: Rule[]): Score {
  const fit = CORE.map(([slot, w]) => ({ slot, w, v: o[slot] ? affinity(o[slot], theme) : 0 }))
  const style = Math.round(MAX.style * fit.reduce((n, f) => n + f.w * f.v, 0))
  const kept = rules.filter((r) => r.ok(o)).length
  const asked = Math.round((MAX.rules * kept) / Math.max(rules.length, 1))

  // Up to two colours besides black and white always work; every further one costs, and red refuses cold company.
  const hues = [...huesOf(o)].filter((h) => h !== 'white' && h !== 'black')
  const clash = hues.includes('red') && hues.some((h) => LOUD.includes(h))
  const colour = Math.max(0, [14, 14, 14, 10, 6, 2, 0, 0, 0][hues.length] - (clash ? 5 : 0))

  // One to three extras that suit the theme. More of them count against her, however fine they are.
  const worn = extrasOf(o)
  const suits = worn.reduce((n, id) => n + affinity(id, theme), 0) / Math.max(worn.length, 1)
  const extras = Math.max(0, Math.round(worn.length ? MAX.extras * (0.3 + 0.7 * suits) - Math.max(0, worn.length - 3) * 5 : 4))

  const parts = { style, rules: asked, colour, extras }
  const total = Math.min(100, style + asked + colour + extras)
  const weak = [...fit].sort((a, b) => b.w * (1 - b.v) - a.w * (1 - a.v))[0]
  const lost: [number, Tip][] = [
    [MAX.rules - asked, { kind: 'rule' }],
    [50 * weak.w * (1 - weak.v), { kind: 'piece', slot: weak.slot }],
    [MAX.colour - colour, { kind: 'colour' }],
    [MAX.extras - extras, { kind: worn.length > 3 ? 'many' : worn.length ? 'extras' : 'bare' }],
  ]
  lost.sort((a, b) => b[0] - a[0])
  return { total, grade: gradeOf(total), parts, tip: lost[0][0] >= 3 ? lost[0][1] : { kind: 'perfect' } }
}
