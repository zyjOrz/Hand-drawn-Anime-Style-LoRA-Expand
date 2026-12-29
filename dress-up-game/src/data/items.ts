import type { LayerDef } from '../engine/types'
import manifest from './manifest.json'

export type Slot = 'back' | 'hair' | 'dress' | 'shoes' | 'head' | 'ears' | 'neck' | 'hand'
export type Category = 'hair' | 'dress' | 'shoes' | 'accessory' | 'scene'

export interface Item {
  id: string
  slot: Slot
  name: string
  note: string
  stars: 3 | 4 | 5
  layers: LayerDef[]
  thumb: string
}
export interface Scene { id: string; name: string; src: string; thumb: string }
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

type Row = [id: string, slot: Slot, name: string, note: string, stars: 3 | 4 | 5]
/** All player-facing item text lives here. */
const ROWS: Row[] = [
  ['hair_raven', 'hair', '墨瀑垂云', '乌发如瀑，梳过一百下才肯出门。', 4],
  ['hair_silver', 'hair', '月华银丝', '用初冬第一场霜纺成的银线。', 5],
  ['hair_rose', 'hair', '蔷薇卷语', '发卷里还留着花园的香气。', 4],
  ['hair_honey', 'hair', '蜜糖麻花', '慢悠悠的午后，慢悠悠地编。', 3],
  ['hair_updo', 'hair', '凌云宫髻', '高高绾起，赴一场宫宴。', 5],
  ['hair_lilac', 'hair', '丁香短歌', '像雨停之后那一小时，轻轻的。', 3],

  ['dress_peony', 'dress', '晓色牡丹', '四十层薄纱，染成日出的颜色。', 5],
  ['dress_phoenix', 'dress', '朱阙凤鸣', '金线绣羽，每一步都有回响。', 5],
  ['dress_midnight', 'dress', '星夜奏鸣', '把夜空裁下来，斜斜地缝。', 5],
  ['dress_jade', 'dress', '青柳拂烟', '风还没来，袖子先动了。', 4],
  ['dress_lavender', 'dress', '紫藤浅梦', '系着缎带的一场白日梦。', 4],
  ['dress_swan', 'dress', '天鹅圆舞', '留给今晚最后一支舞的羽毛。', 4],
  ['dress_gold', 'dress', '鎏金诗行', '烛光倾入丝绸，便成了它。', 5],
  ['dress_tea', 'dress', '玫瑰茶会', '适合松饼、闲话和好天气。', 3],

  ['shoes_glass', 'shoes', '水晶舞鞋', '记得在午夜之前归还。', 5],
  ['shoes_rose', 'shoes', '蔷薇系带', '绕两圈再打结，讨个好彩头。', 4],
  ['shoes_phoenix', 'shoes', '凤纹绣履', '软底轻声，走过长长的回廊。', 4],
  ['shoes_midnight', 'shoes', '坠星高跟', '走过的地方，会亮一小会儿。', 4],
  ['shoes_gold', 'shoes', '暖金凉履', '每一步都踩着日光。', 3],

  ['acc_tiara', 'head', '珍珠冠冕', '女王戴过一次，你可以戴很多次。', 5],
  ['acc_phoenixpin', 'head', '衔珠凤钗', '金翼红穗，低头时轻轻地晃。', 5],
  ['acc_garland', 'head', '晨露花环', '今早刚摘的，还沾着露水。', 3],
  ['acc_butterfly', 'head', '栖蝶发夹', '它可能会飞走，动作轻一点。', 4],
  ['acc_pearlear', 'ears', '双月珠坠', '耳边挂着两轮小小的月亮。', 3],
  ['acc_jadeear', 'ears', '碧穗耳坠', '你一笑，它就叮当响。', 4],
  ['acc_sapphire', 'neck', '沧海月明', '这抹蓝色，还记得大海。', 5],
  ['acc_choker', 'neck', '玫瑰颈带', '把一朵玫瑰贴在心跳旁边。', 3],
  ['acc_fan', 'hand', '弦月折扇', '扇面藏着一弯月，也藏着一个笑。', 4],
  ['acc_lantern', 'hand', '芙蕖灯', '替你照亮穿过花园的路。', 4],
  ['acc_wings', 'back', '流光蝶翼', '向一位好心的精灵借来的。', 5],
]

export const ITEMS: Item[] = ROWS.flatMap(([id, slot, name, note, stars]) => {
  const art = m.items[id]
  return art ? [{ id, slot, name, note, stars, layers: placed(art.layers), thumb: at(art.thumb) }] : []
})
export const ITEM = new Map(ITEMS.map((i) => [i.id, i]))

const SCENE_NAMES: [string, string][] = [
  ['scene_garden', '紫藤花庭'],
  ['scene_palace', '月照宫台'],
  ['scene_hall', '玫瑰舞厅'],
]
export const SCENES: Scene[] = SCENE_NAMES.flatMap(([id, name]) => (m.scenes[id] ? [{ id, name, src: at(m.scenes[id].src), thumb: at(m.scenes[id].thumb) }] : []))

export const categoryOf = (slot: Slot): Category => (slot === 'hair' || slot === 'dress' || slot === 'shoes' ? slot : 'accessory')

export const CATEGORIES: { id: Category; label: string }[] = [
  { id: 'dress', label: '裙装' },
  { id: 'hair', label: '发型' },
  { id: 'shoes', label: '鞋履' },
  { id: 'accessory', label: '饰品' },
  { id: 'scene', label: '场景' },
]
export const ACCESSORY_SLOTS: { id: Slot; label: string }[] = [
  { id: 'head', label: '头饰' },
  { id: 'ears', label: '耳饰' },
  { id: 'neck', label: '颈饰' },
  { id: 'hand', label: '手持' },
  { id: 'back', label: '羽翼' },
]

export const DEFAULT_OUTFIT: Outfit = { hair: 'hair_raven', dress: 'dress_peony', shoes: 'shoes_glass', ears: 'acc_pearlear' }
/** Hair is always worn; everything else can be taken off. */
export const REQUIRED: Slot[] = ['hair']

export function layersFor(outfit: Outfit): LayerDef[] {
  return [...BODY, ...Object.values(outfit).flatMap((id) => (id && ITEM.get(id)?.layers) || [])]
}
