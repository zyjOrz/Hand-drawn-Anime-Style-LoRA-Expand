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
  ['makeup_smile', 'makeup', 4, ['笑眼弯弯', '眼睛弯成两道月牙，藏不住的开心。'], ['Crescent Smile', 'Both eyes curved into little moons. She can’t hide it.']],
  ['makeup_wink', 'makeup', 4, ['俏皮眨眼', '左眼说秘密，右眼替你保密。'], ['Playful Wink', 'One eye tells the secret, the other one keeps it.']],
  ['makeup_shy', 'makeup', 4, ['心跳绯红', '被看了一眼，脸就红到了耳朵尖。'], ['Flushed Cheeks', 'One glance, and she’s pink to the tips of her ears.']],
  ['makeup_star', 'makeup', 5, ['满眼星星', '看见喜欢的东西，眼睛会真的发光。'], ['Starry-Eyed', 'Her eyes really do light up at things she loves.']],
  ['makeup_pout', 'makeup', 3, ['气鼓鼓', '哄一下就好，两下更好。'], ['Little Pout', 'Coax her once and she’s fine. Twice is better.']],
  ['makeup_tear', 'makeup', 5, ['梨花带雨', '泪珠还没落下，月亮先心软了。'], ['Tears of Pearl', 'The moon gives in before the tear can fall.']],
  ['makeup_cool', 'makeup', 4, ['霜月冷颜', '不说话的时候，连风都放轻了脚步。'], ['Cold Moon', 'When she says nothing, even the wind walks softly.']],
  ['makeup_devil', 'makeup', 5, ['小恶魔', '嘴角一勾，准没好事。'], ['Little Devil', 'When that smirk appears, she’s up to something.']],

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
  ['dress_angel', 'dress', 5, ['晨光羽纱', '云朵裁的裙，用第一缕晨光锁边。'], ['Morning Feather', 'Cut from cloud and hemmed with the first light of day.']],
  ['dress_demon', 'dress', 5, ['绯夜魔契', '签下名字之前，记得先看小字。'], ['Crimson Pact', 'Do read the small print before you sign.']],
  ['dress_mage', 'dress', 5, ['星纹法袍', '袖子里装着三个咒语和一块饼干。'], ['Starbound Robe', 'Three spells and one biscuit up the sleeve.']],
  ['dress_egypt', 'dress', 5, ['尼罗金砂', '太阳落进河里，她把它捞起来做了腰带。'], ['Nile Gold', 'The sun fell into the river, so she wore it as a belt.']],
  ['dress_greek', 'dress', 5, ['爱琴海风', '海风替她整理好了每一道褶。'], ['Aegean Breeze', 'Every pleat set in place by the sea wind.']],
  ['dress_jk', 'dress', 4, ['放学以后', '书包里没有作业，只有两张电影票。'], ['After Class', 'No homework in the bag, just two cinema tickets.']],
  ['dress_sailor', 'dress', 4, ['晴空水手', '领结一系，海就在街角。'], ['Sailor Sky', 'Tie the ribbon, and the sea is round the corner.']],

  ['shoes_glass', 'shoes', 5, ['水晶舞鞋', '记得在午夜之前归还。'], ['Crystal Slippers', 'Kindly return before midnight.']],
  ['shoes_rose', 'shoes', 4, ['蔷薇系带', '绕两圈再打结，讨个好彩头。'], ['Rose Ribbons', 'Wrap twice, tie once, for luck.']],
  ['shoes_phoenix', 'shoes', 4, ['凤纹绣履', '软底轻声，走过长长的回廊。'], ['Phoenix Silks', 'Soft soles for long, quiet corridors.']],
  ['shoes_midnight', 'shoes', 4, ['坠星高跟', '走过的地方，会亮一小会儿。'], ['Falling Stars', 'The ground glows a while where she has walked.']],
  ['shoes_gold', 'shoes', 3, ['暖金凉履', '每一步都踩着日光。'], ['Sunlit Sandals', 'Every step lands on sunshine.']],
  ['shoes_boots', 'shoes', 4, ['夜行长靴', '踩过落叶，也踩过薄薄的雪。'], ['Midnight Boots', 'For fallen leaves and the thinnest snow.']],
  ['shoes_loafer', 'shoes', 3, ['课间小皮鞋', '跑过长廊，嗒嗒嗒，刚好赶上铃声。'], ['Recess Loafers', 'Tap, tap, tap down the hall, right on the bell.']],
  ['shoes_sandal', 'shoes', 4, ['神殿绑带', '金色绑带一圈一圈，像缠着日光。'], ['Temple Laces', 'Golden laces, wound round and round like sunlight.']],

  ['acc_tiara', 'head', 5, ['珍珠冠冕', '女王戴过一次，你可以戴很多次。'], ['Pearl Tiara', 'A queen wore it once. You may wear it often.']],
  ['acc_phoenixpin', 'head', 5, ['衔珠凤钗', '金翼红穗，低头时轻轻地晃。'], ['Phoenix Crown', 'Gold wings and red tassels that sway when she bows.']],
  ['acc_garland', 'head', 3, ['晨露花环', '今早刚摘的，还沾着露水。'], ['Dewy Garland', 'Picked this morning, still wet with dew.']],
  ['acc_butterfly', 'head', 4, ['栖蝶发夹', '它可能会飞走，动作轻一点。'], ['Butterfly Clip', 'It may fly away. Move gently.']],
  ['acc_foxears', 'head', 4, ['灵狐耳', '听见有人夸她，会偷偷动一下。'], ['Fox Ears', 'They twitch when someone pays her a compliment.']],
  ['acc_catears', 'head', 4, ['夜猫耳', '铃铛一响，就知道她来了。'], ['Cat Ears', 'One chime of the bell and you know she’s here.']],
  ['acc_halo', 'head', 5, ['天使光环', '做了一件好事，它就会亮一点点。'], ['Angel Halo', 'Every kind deed makes it a little brighter.']],
  ['acc_horns', 'head', 4, ['绯尖魔角', '摸一下，要许一个坏心眼的愿望。'], ['Demon Horns', 'Touch them and make one wicked little wish.']],
  ['acc_witchhat', 'head', 5, ['弯月魔法帽', '帽尖里住着一只爱打瞌睡的猫头鹰。'], ['Crescent Hat', 'A very sleepy owl lives in the tip.']],
  ['acc_laurel', 'head', 4, ['金月桂冠', '颁给今天也很努力的你。'], ['Golden Laurel', 'Awarded to you, for trying hard again today.']],
  ['acc_lotus', 'head', 5, ['尼罗莲冠', '蓝莲花天一亮就开，她天一亮就醒。'], ['Nile Lotus', 'The blue lotus opens at dawn, and so does she.']],
  ['acc_spring', 'head', 4, ['弹弹小夹子', '卷卷的弹簧，走一步，点两下头。'], ['Boing Clips', 'Curly springs that nod twice for every step.']],
  ['acc_clover', 'head', 4, ['幸运四叶草', '头顶长出一株好运，会跟着心情晃。'], ['Lucky Clover', 'A sprig of luck on her head that sways with her mood.']],
  ['acc_crossear', 'ears', 4, ['银十字耳坠', '一枚许给白天，一枚许给黑夜。'], ['Silver Crosses', 'One is promised to the day, the other to the night.']],
  ['acc_pearlear', 'ears', 3, ['双月珠坠', '耳边挂着两轮小小的月亮。'], ['Twin Moons', 'Two tiny moons, one for each ear.']],
  ['acc_jadeear', 'ears', 4, ['碧穗耳坠', '你一笑，它就叮当响。'], ['Jade Tassels', 'They chime when you laugh.']],
  ['acc_sapphire', 'neck', 5, ['沧海月明', '这抹蓝色，还记得大海。'], ['Sea Sapphire', 'A blue that still remembers the ocean.']],
  ['acc_choker', 'neck', 3, ['玫瑰颈带', '把一朵玫瑰贴在心跳旁边。'], ['Rose Choker', 'A rose worn close to the heartbeat.']],
  ['acc_scarf', 'neck', 4, ['红豆围脖', '一头是她的，另一头留给他。'], ['Red Bean Scarf', 'One end is hers. The other is for him.']],
  ['acc_fan', 'hand', 4, ['弦月折扇', '扇面藏着一弯月，也藏着一个笑。'], ['Crescent Fan', 'It hides a moon, and now and then a smile.']],
  ['acc_lantern', 'hand', 4, ['芙蕖灯', '替你照亮穿过花园的路。'], ['Lotus Lantern', 'Lights your way through the garden.']],
  ['acc_sword', 'hand', 5, ['圣翼长剑', '剑很重，不过裙子也不轻。'], ['Winged Sword', 'The blade is heavy. Then again, so are the skirts.']],
  ['acc_wand', 'hand', 5, ['星星魔法棒', '挥一下，今天的烦恼全部变成泡泡。'], ['Star Wand', 'One wave, and the day’s worries turn into bubbles.']],
  ['acc_staff', 'hand', 5, ['紫晶法杖', '借来的月亮，说好了用完就还。'], ['Amethyst Staff', 'The moon is on loan. She promised to give it back.']],
  ['acc_bouquet', 'hand', 4, ['玫瑰花束', '没写名字的卡片，字迹却很眼熟。'], ['Rose Bouquet', 'The card isn’t signed, but you know that handwriting.']],
  ['acc_book', 'hand', 4, ['魔法书', '翻到第一百页，会有人念你的名字。'], ['Spell Book', 'Turn to page one hundred and it will say your name.']],
  ['acc_angelwings', 'back', 5, ['纯白羽翼', '掉下来的每根羽毛，都会变成一个好梦。'], ['Angel Wings', 'Every fallen feather becomes somebody’s good dream.']],
  ['acc_demonwings', 'back', 5, ['暗夜魔翼', '收起来像披风，张开时遮住半个月亮。'], ['Demon Wings', 'Folded, a cloak. Open, they hide half the moon.']],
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
  ['scene_sky', { zh: '云上神殿', en: 'Temple of Clouds' }],
  ['scene_school', { zh: '樱花校道', en: 'Cherry Blossom Lane' }],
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

/** Held upright in a closed hand: rod and hand go under the clothes, so a cuff or a skirt covers what it should. */
const GRIPPED = new Set(['acc_sword', 'acc_wand', 'acc_staff'])
/** Where that hand comes out of each sleeve (canvas px), and how far the hand itself moves up when the clothes are painted around it. */
const GRIP_AT: Record<string, [x: number, y: number, up?: number]> = {
  dress_phoenix: [-9, 42], dress_jade: [-6, 45], dress_mage: [-42, 4, 3], dress_tweed: [30, 0], dress_coat: [4, -10], dress_sailor: [26, -34],
  dress_peony: [0, 0, 3], dress_swan: [0, 0, 3], dress_tea: [0, 0, 3],
}

const FUR_EARS = new Set(['acc_foxears', 'acc_catears'])
/** Fur ears close in on the narrower hairstyles: how far each moves towards the middle, and down (canvas px). */
const EARS_AT: Record<string, [inward: number, down: number]> = {
  hair_silver: [22, 18], hair_honey: [22, 22], hair_lilac: [8, 8],
}
/** Horns grow a little further in, and lower, where the hair lies flatter (canvas px). */
const HORNS_AT: Record<string, [inward: number, down: number]> = {
  hair_raven: [2, 6], hair_silver: [16, 18], hair_rose: [2, 6], hair_honey: [14, 18], hair_updo: [6, 4], hair_lilac: [10, 10], hair_violet: [8, 8],
}
/** How far hats and wreaths come down onto each hairstyle (canvas px). */
const HAT_AT: Record<string, Record<string, number>> = {
  acc_witchhat: { hair_raven: 24, hair_silver: 30, hair_rose: 22, hair_honey: 30, hair_updo: 14, hair_lilac: 24, hair_violet: 22 },
  acc_laurel: { hair_silver: 12, hair_honey: 12, hair_updo: 4, hair_lilac: 6, hair_violet: 6 },
  acc_lotus: { hair_silver: 8, hair_honey: 8 },
}
/** Top of the hair above her right brow, above her left brow and in the middle (canvas px): what is pinned up there, or floats above it, follows. */
const TOP_AT: Record<string, [right: number, left: number, middle: number]> = {
  hair_raven: [190, 184, 165], hair_silver: [211, 207, 184], hair_rose: [186, 179, 159], hair_honey: [210, 207, 186], hair_updo: [177, 172, 94], hair_lilac: [180, 184, 159], hair_violet: [193, 186, 167],
}
/** Hair that falls over her left side: a single tail goes to the other one. */
const TAIL_RIGHT = new Set(['hair_violet'])

export function layersFor(outfit: Outfit): LayerDef[] {
  const hair = outfit.hair ?? '', [cx, cy] = CLIP_AT[hair] ?? CLIP_AT.hair_raven
  const place = (id: string): LayerDef[] => {
    const { layers = [], alt } = ITEM.get(id) ?? {}
    // The bit of skirt behind her own open hand only shows when the closed one takes its place.
    if (id === outfit.dress && !GRIPPED.has(outfit.hand ?? '')) return layers.filter((l) => l.tag !== 'fill')
    if (id === outfit.clip) return layers.map((l) => ({ ...l, x: cx - l.w / 2, y: cy - l.h / 2 }))
    const held = id === outfit.hand && HAND_AT[outfit.dress ?? '']?.[id]
    if (held) return layers.map((l) => ({ ...l, x: l.x + held[0], y: l.y + held[1] }))
    const grip = GRIPPED.has(id) && GRIP_AT[outfit.dress ?? '']
    if (grip) return layers.map((l) => ({ ...l, x: l.x + grip[0], y: l.y + grip[1], z: l.z + (l.hides ? grip[2] ?? 0 : 0) }))
    const ears = FUR_EARS.has(id) ? EARS_AT[hair] : id === 'acc_horns' && HORNS_AT[hair]
    if (ears) return layers.map((l, i) => ({ ...l, x: l.x + (i ? -ears[0] : ears[0]), y: l.y + ears[1] }))
    const down = HAT_AT[id]?.[hair]
    if (down) return layers.map((l) => ({ ...l, y: l.y + down }))
    const top = TOP_AT[hair] ?? TOP_AT.hair_raven
    if (id === 'acc_spring') return layers.map((l, i) => ({ ...l, y: l.y + top[i] - 156 }))
    if (id === 'acc_clover') return layers.map((l) => ({ ...l, x: l.x - (hair === 'hair_violet' ? 34 : 0), y: l.y + top[2] - 157 }))
    if (id === 'acc_halo') return layers.map((l) => ({ ...l, y: l.y + (hair === 'hair_violet' ? 84 : top[2]) - 165 }))
    return alt && TAIL_RIGHT.has(hair) ? alt : layers
  }
  return [...BODY, ...Object.values(outfit).flatMap((id) => (id ? place(id) : []))]
}
