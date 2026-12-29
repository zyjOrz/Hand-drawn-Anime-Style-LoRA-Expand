import type { LayerDef } from '../engine/types'
import { TEXT, type Lang, type Words } from '../i18n'
import manifest from './manifest.json'

export type Slot = 'back' | 'hair' | 'makeup' | 'dress' | 'shoes' | 'head' | 'clip' | 'ears' | 'neck' | 'hand'
export type Category = 'hair' | 'makeup' | 'dress' | 'shoes' | 'accessory' | 'scene'

export interface Item {
  id: string
  slot: Slot
  name: Words
  note: Words
  stars: 3 | 4 | 5
  layers: LayerDef[]
  /** The same piece on her other side. */
  alt?: LayerDef[]
  thumb: string
}
export interface Scene { id: string; name: Words; src: string; thumb: string }
export type Outfit = Partial<Record<Slot, string>>

interface Manifest {
  canvas: { w: number; h: number }
  body: LayerDef[]
  items: Record<string, { layers: LayerDef[]; alt?: LayerDef[]; thumb: string }>
  scenes: Record<string, { src: string; thumb: string }>
}
const m = manifest as unknown as Manifest

export const FIGURE = m.canvas
/** The generated paths start at the site root; the game may live in a sub-folder. */
const at = (src: string) => import.meta.env.BASE_URL + src.slice(1)
const placed = (layers: LayerDef[]) => layers.map((l) => ({ ...l, src: at(l.src) }))
export const BODY = placed(m.body)

type Row = [id: string, slot: Slot, stars: 3 | 4 | 5, zh: [name: string, note: string], en: [name: string, note: string]]
/** All player-facing item text lives here. */
const ROWS: Row[] = [
  ['hair_raven', 'hair', 4, ['墨瀑垂云', '乌发如瀑，梳过一百下才肯出门。'], ['Raven Falls', 'A hundred strokes of the comb before she leaves the house.']],
  ['hair_silver', 'hair', 5, ['月华银丝', '用初冬第一场霜纺成的银线。'], ['Moonspun Silver', 'Spun from the first frost of winter.']],
  ['hair_rose', 'hair', 4, ['蔷薇卷语', '发卷里还留着花园的香气。'], ['Rose Ringlets', 'The scent of the garden still lingers in the curls.']],
  ['hair_honey', 'hair', 3, ['蜜糖麻花', '慢悠悠的午后，慢悠悠地编。'], ['Honey Braid', 'A slow afternoon, slowly braided.']],
  ['hair_updo', 'hair', 5, ['凌云宫髻', '高高绾起，赴一场宫宴。'], ['Court Updo', 'Pinned up high for an evening at the palace.']],
  ['hair_violet', 'hair', 5, ['流霞高马尾', '她一转身，整片晚霞都跟着转。'], ['Violet Comet', 'When she turns, the whole sunset turns with her.']],
  ['hair_lilac', 'hair', 3, ['丁香短歌', '像雨停之后那一小时，轻轻的。'], ['Lilac Bob', 'Light as the hour after rain.']],

  ['makeup_natural', 'makeup', 3, ['原版·琥珀', '一双映着烛光的琥珀色眼睛，本来的样子就很好。'], ['Original Amber', 'Amber eyes that catch the candlelight, just as she is.']],
  ['makeup_teal', 'makeup', 4, ['碧海蓝绿', '蓝绿色的眼睛，配蜜桃腮红和珊瑚唇。'], ['Lagoon Teal', 'Blue-green eyes with peach blush and coral lips.']],
  ['makeup_violet', 'makeup', 4, ['紫夜星眸', '紫色的眼睛，配薄藕眼影和莓果唇。'], ['Violet Nightfall', 'Violet eyes with lilac shadow and berry lips.']],
  ['makeup_red', 'makeup', 4, ['绯红蔷薇', '红色的眼睛，配玫瑰眼影和正红唇。'], ['Scarlet Rose', 'Red eyes with rose shadow and true red lips.']],

  ['dress_peony', 'dress', 5, ['晓色牡丹', '四十层薄纱，染成日出的颜色。'], ['Dawn Peony', 'Forty layers of gauze, dyed the color of sunrise.']],
  ['dress_phoenix', 'dress', 5, ['朱阙凤鸣', '金线绣羽，每一步都有回响。'], ['Phoenix Song', 'Feathers in gold thread that echo as she walks.']],
  ['dress_midnight', 'dress', 5, ['星夜奏鸣', '把夜空裁下来，斜斜地缝。'], ['Starlit Sonata', 'A piece of the night sky, cut on the bias.']],
  ['dress_jade', 'dress', 4, ['青柳拂烟', '风还没来，袖子先动了。'], ['Willow Mist', 'The sleeves stir before the breeze arrives.']],
  ['dress_lavender', 'dress', 4, ['紫藤浅梦', '系着缎带的一场白日梦。'], ['Wisteria Dream', 'A daydream tied up with ribbon.']],
  ['dress_swan', 'dress', 4, ['天鹅圆舞', '留给今晚最后一支舞的羽毛。'], ['Swan Waltz', 'Feathers saved for the last dance tonight.']],
  ['dress_gold', 'dress', 5, ['鎏金诗行', '烛光倾入丝绸，便成了它。'], ['Gilded Verse', 'Candlelight, poured into silk.']],
  ['dress_tea', 'dress', 3, ['玫瑰茶会', '适合松饼、闲话和好天气。'], ['Rose Tea Party', 'For scones, small talk and fine weather.']],
  ['dress_coat', 'dress', 5, ['冬日来信', '口袋很深，刚好放得下两个人的手。'], ['Winter Letter', 'Pockets deep enough for two hands.']],
  ['dress_plaid', 'dress', 4, ['红格初雪', '毛衣软软的，裙摆一跳一跳的。'], ['First Snow Plaid', 'A soft sweater and a skirt with a skip in it.']],
  ['dress_tweed', 'dress', 5, ['午后橱窗', '路过每一面玻璃，都想多看一眼。'], ['Window Shopping', 'Every pane of glass is worth a second look.']],

  ['shoes_glass', 'shoes', 5, ['水晶舞鞋', '记得在午夜之前归还。'], ['Crystal Slippers', 'Kindly return before midnight.']],
  ['shoes_rose', 'shoes', 4, ['蔷薇系带', '绕两圈再打结，讨个好彩头。'], ['Rose Ribbons', 'Wrap twice, tie once, for luck.']],
  ['shoes_phoenix', 'shoes', 4, ['凤纹绣履', '软底轻声，走过长长的回廊。'], ['Phoenix Silks', 'Soft soles for long, quiet corridors.']],
  ['shoes_midnight', 'shoes', 4, ['坠星高跟', '走过的地方，会亮一小会儿。'], ['Falling Stars', 'The ground glows a while where she has walked.']],
  ['shoes_gold', 'shoes', 3, ['暖金凉履', '每一步都踩着日光。'], ['Sunlit Sandals', 'Every step lands on sunshine.']],
  ['shoes_boots', 'shoes', 4, ['夜行长靴', '踩过落叶，也踩过薄薄的雪。'], ['Midnight Boots', 'For fallen leaves and the thinnest snow.']],

  ['acc_tiara', 'head', 5, ['珍珠冠冕', '女王戴过一次，你可以戴很多次。'], ['Pearl Tiara', 'A queen wore it once. You may wear it often.']],
  ['acc_phoenixpin', 'head', 5, ['衔珠凤钗', '金翼红穗，低头时轻轻地晃。'], ['Phoenix Crown', 'Gold wings and red tassels that sway when she bows.']],
  ['acc_garland', 'head', 3, ['晨露花环', '今早刚摘的，还沾着露水。'], ['Dewy Garland', 'Picked this morning, still wet with dew.']],
  ['acc_butterfly', 'head', 4, ['栖蝶发夹', '它可能会飞走，动作轻一点。'], ['Butterfly Clip', 'It may fly away. Move gently.']],
  ['acc_foxears', 'head', 4, ['灵狐耳', '听见有人夸她，会偷偷动一下。'], ['Fox Ears', 'They twitch when someone pays her a compliment.']],
  ['acc_catears', 'head', 4, ['夜猫耳', '铃铛一响，就知道她来了。'], ['Cat Ears', 'One chime of the bell and you know she’s here.']],
  ['acc_pearlear', 'ears', 3, ['双月珠坠', '耳边挂着两轮小小的月亮。'], ['Twin Moons', 'Two tiny moons, one for each ear.']],
  ['acc_jadeear', 'ears', 4, ['碧穗耳坠', '你一笑，它就叮当响。'], ['Jade Tassels', 'They chime when you laugh.']],
  ['acc_sapphire', 'neck', 5, ['沧海月明', '这抹蓝色，还记得大海。'], ['Sea Sapphire', 'A blue that still remembers the ocean.']],
  ['acc_choker', 'neck', 3, ['玫瑰颈带', '把一朵玫瑰贴在心跳旁边。'], ['Rose Choker', 'A rose worn close to the heartbeat.']],
  ['acc_scarf', 'neck', 4, ['红豆围脖', '一头是她的，另一头留给他。'], ['Red Bean Scarf', 'One end is hers. The other is for him.']],
  ['acc_fan', 'hand', 4, ['弦月折扇', '扇面藏着一弯月，也藏着一个笑。'], ['Crescent Fan', 'It hides a moon, and now and then a smile.']],
  ['acc_lantern', 'hand', 4, ['芙蕖灯', '替你照亮穿过花园的路。'], ['Lotus Lantern', 'Lights your way through the garden.']],
  ['acc_wings', 'back', 5, ['流光蝶翼', '向一位好心的精灵借来的。'], ['Fairy Wings', 'Borrowed from a kind fairy.']],
  ['acc_ninetails', 'back', 5, ['九尾月华', '每修行一百年，就多一条。她从不说自己几岁。'], ['Nine Tails', 'One for every hundred years. She never says how old she is.']],
  ['acc_foxtail', 'back', 5, ['云朵狐尾', '说谎的时候，它会先摇起来。'], ['Cloud Fox Tail', 'It starts to sway whenever she tells a fib.']],
  ['acc_cattail', 'back', 4, ['墨猫绫尾', '系着红绫，走到哪儿响到哪儿。'], ['Ribboned Cat Tail', 'A red ribbon, a gold bell, and a mind of its own.']],
]

const FINISH: [zh: string, en: string][] = [
  ['切面水晶里，藏着一个名字。', 'Cut crystal, with a name hidden inside.'],
  ['珍珠母贝磨成的字，温温润润的。', 'Mother-of-pearl, polished until it glows.'],
  ['金子做的字，沿着笔画嵌满宝石。', 'A gold letter with gems set along every stroke.'],
]
for (let i = 0; i < 26; i++) {
  const c = String.fromCharCode(97 + i), C = c.toUpperCase()
  ROWS.push([`clip_${c}`, 'clip', 3, [`${C} 字发卡`, FINISH[i % 3][0]], [`Letter ${C}`, FINISH[i % 3][1]]])
}

export const ITEMS: Item[] = ROWS.flatMap(([id, slot, stars, zh, en]) => {
  const art = m.items[id]
  return art ? [{ id, slot, name: { zh: zh[0], en: en[0] }, note: { zh: zh[1], en: en[1] }, stars, layers: placed(art.layers), alt: art.alt && placed(art.alt), thumb: at(art.thumb) }] : []
})
export const ITEM = new Map(ITEMS.map((i) => [i.id, i]))

const SCENE_NAMES: [id: string, name: Words][] = [
  ['scene_garden', { zh: '紫藤花庭', en: 'Wisteria Court' }],
  ['scene_palace', { zh: '月照宫台', en: 'Moonlit Palace' }],
  ['scene_hall', { zh: '玫瑰舞厅', en: 'Rose Ballroom' }],
  ['scene_snow', { zh: '初雪长街', en: 'First Snow Street' }],
]
export const SCENES: Scene[] = SCENE_NAMES.flatMap(([id, name]) => (m.scenes[id] ? [{ id, name, src: at(m.scenes[id].src), thumb: at(m.scenes[id].thumb) }] : []))

export const categoryOf = (slot: Slot): Category => (slot === 'hair' || slot === 'makeup' || slot === 'dress' || slot === 'shoes' ? slot : 'accessory')

export const CATEGORIES: Category[] = ['dress', 'hair', 'makeup', 'shoes', 'accessory', 'scene']
export const ACCESSORY_SLOTS = ['head', 'clip', 'ears', 'neck', 'hand', 'back'] as const

/** A look is named after its dress, or after the hair when no dress is worn. */
export const nameOf = (o: Outfit, lang: Lang) => (ITEM.get(o.dress ?? '') ?? ITEM.get(o.hair ?? ''))?.name[lang] ?? TEXT[lang].untitled

export const DEFAULT_OUTFIT: Outfit = { hair: 'hair_raven', makeup: 'makeup_natural', dress: 'dress_peony', shoes: 'shoes_glass', ears: 'acc_pearlear' }
/** Hair and a face are always worn; everything else can be taken off. */
export const REQUIRED: Slot[] = ['hair', 'makeup']

/** Where a letter clip sits on each hairstyle: the middle of the clip, in figure pixels. */
const CLIP_AT: Record<string, [x: number, y: number]> = {
  hair_raven: [548, 268], hair_silver: [558, 266], hair_rose: [556, 262], hair_honey: [566, 262], hair_updo: [560, 262], hair_lilac: [556, 266], hair_violet: [566, 262],
}

/** In these sleeves one hand rests a little closer to her, so what it holds moves along (canvas px). */
const HAND_AT: Record<string, Record<string, [number, number]>> = {
  dress_plaid: { acc_fan: [-45, 10] },
  dress_tweed: { acc_lantern: [74, 34] },
}

const FUR_EARS = new Set(['acc_foxears', 'acc_catears'])
/** Fur ears close in on the narrower hairstyles: how far each moves towards the middle, and down (canvas px). */
const EARS_AT: Record<string, [inward: number, down: number]> = {
  hair_silver: [22, 18], hair_honey: [22, 22], hair_lilac: [8, 8],
}
/** Hair that falls over her left side: a single tail goes to the other one. */
const TAIL_RIGHT = new Set(['hair_violet'])

export function layersFor(outfit: Outfit): LayerDef[] {
  const hair = outfit.hair ?? '', [cx, cy] = CLIP_AT[hair] ?? CLIP_AT.hair_raven
  const place = (id: string): LayerDef[] => {
    const { layers = [], alt } = ITEM.get(id) ?? {}
    if (id === outfit.clip) return layers.map((l) => ({ ...l, x: cx - l.w / 2, y: cy - l.h / 2 }))
    const held = id === outfit.hand && HAND_AT[outfit.dress ?? '']?.[id]
    if (held) return layers.map((l) => ({ ...l, x: l.x + held[0], y: l.y + held[1] }))
    const ears = FUR_EARS.has(id) && EARS_AT[hair]
    if (ears) return layers.map((l, i) => ({ ...l, x: l.x + (i ? -ears[0] : ears[0]), y: l.y + ears[1] }))
    return alt && TAIL_RIGHT.has(hair) ? alt : layers
  }
  return [...BODY, ...Object.values(outfit).flatMap((id) => (id ? place(id) : []))]
}
