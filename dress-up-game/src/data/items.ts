import type { LayerDef } from '../engine/types'
import { TEXT, type Lang, type Words } from '../i18n'
import manifest from './manifest.json'

export type Slot = 'back' | 'hair' | 'dress' | 'shoes' | 'head' | 'ears' | 'neck' | 'hand'
export type Category = 'hair' | 'dress' | 'shoes' | 'accessory' | 'scene'

export interface Item {
  id: string
  slot: Slot
  name: Words
  note: Words
  stars: 3 | 4 | 5
  layers: LayerDef[]
  thumb: string
}
export interface Scene { id: string; name: Words; src: string; thumb: string }
export type Outfit = Partial<Record<Slot, string>>

interface Manifest {
  canvas: { w: number; h: number }
  body: LayerDef[]
  items: Record<string, { layers: LayerDef[]; thumb: string }>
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
  ['hair_lilac', 'hair', 3, ['丁香短歌', '像雨停之后那一小时，轻轻的。'], ['Lilac Bob', 'Light as the hour after rain.']],

  ['dress_peony', 'dress', 5, ['晓色牡丹', '四十层薄纱，染成日出的颜色。'], ['Dawn Peony', 'Forty layers of gauze, dyed the color of sunrise.']],
  ['dress_phoenix', 'dress', 5, ['朱阙凤鸣', '金线绣羽，每一步都有回响。'], ['Phoenix Song', 'Feathers in gold thread that echo as she walks.']],
  ['dress_midnight', 'dress', 5, ['星夜奏鸣', '把夜空裁下来，斜斜地缝。'], ['Starlit Sonata', 'A piece of the night sky, cut on the bias.']],
  ['dress_jade', 'dress', 4, ['青柳拂烟', '风还没来，袖子先动了。'], ['Willow Mist', 'The sleeves stir before the breeze arrives.']],
  ['dress_lavender', 'dress', 4, ['紫藤浅梦', '系着缎带的一场白日梦。'], ['Wisteria Dream', 'A daydream tied up with ribbon.']],
  ['dress_swan', 'dress', 4, ['天鹅圆舞', '留给今晚最后一支舞的羽毛。'], ['Swan Waltz', 'Feathers saved for the last dance tonight.']],
  ['dress_gold', 'dress', 5, ['鎏金诗行', '烛光倾入丝绸，便成了它。'], ['Gilded Verse', 'Candlelight, poured into silk.']],
  ['dress_tea', 'dress', 3, ['玫瑰茶会', '适合松饼、闲话和好天气。'], ['Rose Tea Party', 'For scones, small talk and fine weather.']],

  ['shoes_glass', 'shoes', 5, ['水晶舞鞋', '记得在午夜之前归还。'], ['Crystal Slippers', 'Kindly return before midnight.']],
  ['shoes_rose', 'shoes', 4, ['蔷薇系带', '绕两圈再打结，讨个好彩头。'], ['Rose Ribbons', 'Wrap twice, tie once, for luck.']],
  ['shoes_phoenix', 'shoes', 4, ['凤纹绣履', '软底轻声，走过长长的回廊。'], ['Phoenix Silks', 'Soft soles for long, quiet corridors.']],
  ['shoes_midnight', 'shoes', 4, ['坠星高跟', '走过的地方，会亮一小会儿。'], ['Falling Stars', 'The ground glows a while where she has walked.']],
  ['shoes_gold', 'shoes', 3, ['暖金凉履', '每一步都踩着日光。'], ['Sunlit Sandals', 'Every step lands on sunshine.']],

  ['acc_tiara', 'head', 5, ['珍珠冠冕', '女王戴过一次，你可以戴很多次。'], ['Pearl Tiara', 'A queen wore it once. You may wear it often.']],
  ['acc_phoenixpin', 'head', 5, ['衔珠凤钗', '金翼红穗，低头时轻轻地晃。'], ['Phoenix Crown', 'Gold wings and red tassels that sway when she bows.']],
  ['acc_garland', 'head', 3, ['晨露花环', '今早刚摘的，还沾着露水。'], ['Dewy Garland', 'Picked this morning, still wet with dew.']],
  ['acc_butterfly', 'head', 4, ['栖蝶发夹', '它可能会飞走，动作轻一点。'], ['Butterfly Clip', 'It may fly away. Move gently.']],
  ['acc_pearlear', 'ears', 3, ['双月珠坠', '耳边挂着两轮小小的月亮。'], ['Twin Moons', 'Two tiny moons, one for each ear.']],
  ['acc_jadeear', 'ears', 4, ['碧穗耳坠', '你一笑，它就叮当响。'], ['Jade Tassels', 'They chime when you laugh.']],
  ['acc_sapphire', 'neck', 5, ['沧海月明', '这抹蓝色，还记得大海。'], ['Sea Sapphire', 'A blue that still remembers the ocean.']],
  ['acc_choker', 'neck', 3, ['玫瑰颈带', '把一朵玫瑰贴在心跳旁边。'], ['Rose Choker', 'A rose worn close to the heartbeat.']],
  ['acc_fan', 'hand', 4, ['弦月折扇', '扇面藏着一弯月，也藏着一个笑。'], ['Crescent Fan', 'It hides a moon, and now and then a smile.']],
  ['acc_lantern', 'hand', 4, ['芙蕖灯', '替你照亮穿过花园的路。'], ['Lotus Lantern', 'Lights your way through the garden.']],
  ['acc_wings', 'back', 5, ['流光蝶翼', '向一位好心的精灵借来的。'], ['Fairy Wings', 'Borrowed from a kind fairy.']],
]

export const ITEMS: Item[] = ROWS.flatMap(([id, slot, stars, zh, en]) => {
  const art = m.items[id]
  return art ? [{ id, slot, name: { zh: zh[0], en: en[0] }, note: { zh: zh[1], en: en[1] }, stars, layers: placed(art.layers), thumb: at(art.thumb) }] : []
})
export const ITEM = new Map(ITEMS.map((i) => [i.id, i]))

const SCENE_NAMES: [id: string, name: Words][] = [
  ['scene_garden', { zh: '紫藤花庭', en: 'Wisteria Court' }],
  ['scene_palace', { zh: '月照宫台', en: 'Moonlit Palace' }],
  ['scene_hall', { zh: '玫瑰舞厅', en: 'Rose Ballroom' }],
]
export const SCENES: Scene[] = SCENE_NAMES.flatMap(([id, name]) => (m.scenes[id] ? [{ id, name, src: at(m.scenes[id].src), thumb: at(m.scenes[id].thumb) }] : []))

export const categoryOf = (slot: Slot): Category => (slot === 'hair' || slot === 'dress' || slot === 'shoes' ? slot : 'accessory')

export const CATEGORIES: Category[] = ['dress', 'hair', 'shoes', 'accessory', 'scene']
export const ACCESSORY_SLOTS = ['head', 'ears', 'neck', 'hand', 'back'] as const

/** A look is named after its dress, or after the hair when no dress is worn. */
export const nameOf = (o: Outfit, lang: Lang) => (ITEM.get(o.dress ?? '') ?? ITEM.get(o.hair ?? ''))?.name[lang] ?? TEXT[lang].untitled

export const DEFAULT_OUTFIT: Outfit = { hair: 'hair_raven', dress: 'dress_peony', shoes: 'shoes_glass', ears: 'acc_pearlear' }
/** Hair is always worn; everything else can be taken off. */
export const REQUIRED: Slot[] = ['hair']

export function layersFor(outfit: Outfit): LayerDef[] {
  return [...BODY, ...Object.values(outfit).flatMap((id) => (id && ITEM.get(id)?.layers) || [])]
}
