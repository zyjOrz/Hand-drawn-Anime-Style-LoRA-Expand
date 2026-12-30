import type { LayerDef } from '../engine/types'
import { TEXT, type Lang, type Words } from '../i18n'
import type { EffectId } from '../engine/effects'
import manifest from './manifest.json'

export type Slot = 'back' | 'hair' | 'makeup' | 'dress' | 'shoes' | 'head' | 'clip' | 'ears' | 'neck' | 'hand' | 'brow' | 'mask' | 'elf' | 'legs'
export type Category = 'hair' | 'makeup' | 'dress' | 'shoes' | 'accessory' | 'scene' | 'effect'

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
  ['hair_sakura', 'hair', 4, ['樱吹双尾', '她一蹦一跳，发尾就下起花瓣雨。'], ['Petal Twintails', 'Every skip shakes down a little rain of petals.']],
  ['hair_sunny', 'hair', 4, ['浅金海浪', '午后三点的阳光，烫成了大波浪。'], ['Golden Tide', 'Three o’clock sunshine, set in long loose waves.']],
  ['hair_ice', 'hair', 5, ['冰川流瀑', '从雪线一路蓝到深海，走路要小心别踩到。'], ['Glacier Falls', 'From snowline to deep blue. Mind you don’t step on it.']],
  ['hair_hime', 'hair', 4, ['墨玉姬发', '齐得像用月光比着剪的。'], ['Ink Hime Cut', 'Cut so straight you’d think the moon held the ruler.']],
  ['hair_latte', 'hair', 3, ['奶茶丸子', '三分糖，去冰，加一颗丸子。'], ['Milk Tea Bun', 'Less sugar, no ice, one bun on top.']],
  ['hair_wine', 'hair', 5, ['酒红长夜', '发尾打着卷，像没说完的半句话。'], ['Burgundy Night', 'Each curl ends like a sentence left unfinished.']],
  ['hair_bunbun', 'hair', 4, ['雪团双丸', '两团新雪，系着蓝丝带，不会化。'], ['Snowball Buns', 'Two balls of fresh snow in blue ribbon. They never melt.']],
  ['hair_ink', 'hair', 4, ['束发惊鸿', '红绳一系，转身就是一阵风。'], ['Ribboned Comet', 'One red ribbon, one turn, and she’s gone like the wind.']],
  ['hair_mint', 'hair', 4, ['薄荷苏打', '每一个卷里都冒着小小的气泡。'], ['Mint Soda', 'There’s a tiny fizz in every curl.']],
  ['hair_frost', 'hair', 5, ['霜花侧辫', '把冬天的花，一朵一朵编进辫子里。'], ['Frostflower Braid', 'Winter’s flowers, braided in one by one.']],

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
  ['makeup_hetero', 'makeup', 5, ['蓝粉异瞳', '一只眼睛装着天空，一只装着晚霞。'], ['Cotton Candy Eyes', 'One eye holds the sky, the other the sunset.']],
  ['makeup_goldslit', 'makeup', 5, ['金色竖瞳', '盯着你看的时候，记得慢慢后退。'], ['Golden Slit', 'If she looks at you like that, back away slowly.']],
  ['makeup_icemole', 'makeup', 5, ['冰蓝泪痣', '月亮在她眼下，轻轻点了一笔。'], ['Ice Blue Tear', 'The moon left one small dot beneath her eye.']],
  ['makeup_serene', 'makeup', 4, ['闭眼微笑', '嘘，她正听见花开的声音。'], ['Quiet Smile', 'Hush. She’s listening to a flower open.']],
  ['makeup_heart', 'makeup', 4, ['眼下爱心', '喜欢藏不住，干脆画在脸上。'], ['Little Heart', 'She couldn’t hide it, so she drew it on her cheek.']],
  ['makeup_frost', 'makeup', 5, ['白睫银瞳', '雪落在睫毛上，就不肯走了。'], ['Frosted Lashes', 'The snow landed on her lashes and decided to stay.']],
  ['makeup_tipsy', 'makeup', 4, ['微醺腮红', '只喝了一小口，真的只有一小口。'], ['Tipsy Blush', 'Just one sip. Honestly, only the one.']],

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
  ['dress_bride', 'dress', 5, ['月下誓约', '蕾丝是旧信纸的花纹，裙摆写满“我愿意”。'], ['Moonlit Vow', 'Lace like old love letters, and a train that says yes.']],
  ['dress_blackswan', 'dress', 5, ['黑天鹅之吻', '最后一幕，她选了夜色那一边。'], ['Black Swan’s Kiss', 'In the last act, she takes the side of the night.']],
  ['dress_mermaid', 'dress', 5, ['深海人鱼', '裙摆一甩，整片海都跟着她上岸。'], ['Deep Sea Mermaid', 'One flick of the hem and the whole sea comes ashore.']],
  ['dress_kitsune', 'dress', 5, ['九尾妖姬', '她笑了一下，灯就都灭了。'], ['Nine-Tailed Siren', 'She smiled once, and every lantern went out.']],
  ['dress_moonfairy', 'dress', 5, ['月宫仙子', '月亮把最亮的一块，裁给了她。'], ['Moon Palace Fairy', 'The moon cut its brightest piece just for her.']],
  ['dress_sakura', 'dress', 5, ['花见物语', '花开七日，她每天都穿这一件来。'], ['Blossom Viewing', 'The blossoms last seven days. She wears this to each one.']],
  ['dress_parfait', 'dress', 4, ['草莓芭菲', '奶油三层，草莓九颗，请勿舔裙子。'], ['Strawberry Parfait', 'Three layers of cream, nine berries. Please don’t lick the dress.']],
  ['dress_vampire', 'dress', 5, ['午夜吸血姬', '赴宴请走正门，离开要看她心情。'], ['Midnight Vampiress', 'Do use the front door. Leaving is up to her.']],
  ['dress_forest', 'dress', 4, ['森林精灵', '今早还是一根藤，中午就开成了裙子。'], ['Forest Sprite', 'A vine this morning. By noon it had bloomed into a dress.']],
  ['dress_dancer', 'dress', 5, ['西域舞姬', '铃铛响过三声，大漠也安静下来。'], ['Silk Road Dancer', 'Three chimes of her bells and the desert holds its breath.']],
  ['dress_idol', 'dress', 4, ['星轨偶像', '灯亮了，今晚的星星都站在台上。'], ['Star Trail Idol', 'Lights up. Tonight the stars are all on stage.']],
  ['dress_rainy', 'dress', 4, ['雨天邂逅', '忘了带伞的那天，遇见了他。'], ['Rainy Encounter', 'She met him on the one day she forgot her umbrella.']],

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
  ['acc_veil', 'head', 5, ['婚纱头纱', '隔着一层薄雾，他看了很久很久。'], ['Bridal Veil', 'Through a little mist, he looked for a long, long time.']],
  ['acc_crystal', 'head', 5, ['水晶皇冠', '冰做的，所以只封给不心软的女王。'], ['Crystal Crown', 'Made of ice, for queens who don’t melt easily.']],
  ['acc_antlers', 'head', 5, ['林间鹿角', '春天一到，角上也会开花。'], ['Woodland Antlers', 'Come spring, even the antlers are in bloom.']],
  ['acc_bunnyears', 'head', 4, ['雪兔耳', '竖起来是在听八卦，垂下来是困了。'], ['Bunny Ears', 'Up for gossip, down for naps.']],
  ['acc_bigbow', 'head', 4, ['巨大蝴蝶结', '今天的她是一份礼物，请轻拿轻放。'], ['Giant Bow', 'Today she’s a present. Handle with care.']],
  ['acc_moonbrow', 'brow', 5, ['月牙额饰', '一弯小月亮，垂在两道眉的正中间。'], ['Crescent Circlet', 'A small moon that hangs right between her brows.']],
  ['acc_huadian', 'brow', 4, ['花钿', '指尖一点红，便是一整个春天。'], ['Blossom Mark', 'One touch of red, and it’s spring.']],
  ['acc_glasses', 'mask', 3, ['金丝眼镜', '戴上它，读信的样子会更认真一点。'], ['Gold-Rimmed Glasses', 'They make her look very serious about love letters.']],
  ['acc_fairymask', 'mask', 5, ['蝴蝶假面', '跳完这支舞，再告诉你名字。'], ['Butterfly Mask', 'One dance first. Then she’ll tell you her name.']],
  ['acc_crossear', 'ears', 4, ['银十字耳坠', '一枚许给白天，一枚许给黑夜。'], ['Silver Crosses', 'One is promised to the day, the other to the night.']],
  ['acc_pearlear', 'ears', 3, ['双月珠坠', '耳边挂着两轮小小的月亮。'], ['Twin Moons', 'Two tiny moons, one for each ear.']],
  ['acc_jadeear', 'ears', 4, ['碧穗耳坠', '你一笑，它就叮当响。'], ['Jade Tassels', 'They chime when you laugh.']],
  ['acc_elfears', 'elf', 4, ['精灵耳', '能听见三里外，有人在夸她。'], ['Elf Ears', 'She can hear a compliment from three miles away.']],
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
  ['acc_paperbrella', 'hand', 4, ['油纸伞', '烟雨落在伞上，都变成了诗。'], ['Paper Parasol', 'Even drizzle turns to poetry on this one.']],
  ['acc_clearbrella', 'hand', 3, ['透明雨伞', '这样就能一边走，一边看雨。'], ['Clear Umbrella', 'For watching the rain while you walk in it.']],
  ['acc_plush', 'hand', 3, ['毛绒兔子', '它叫团子，睡前要听一个故事。'], ['Plush Bunny', 'His name is Dumpling. He needs a story before bed.']],
  ['acc_mic', 'hand', 4, ['星光麦克风', '试音，一，二，喜欢你。'], ['Starlight Mic', 'Testing. One, two, I like you.']],
  ['acc_moonback', 'back', 5, ['鎏金弯月', '她没有摘月亮，是月亮自己跟来的。'], ['Golden Crescent', 'She never took the moon. It simply followed her home.']],
  ['acc_angelwings', 'back', 5, ['纯白羽翼', '掉下来的每根羽毛，都会变成一个好梦。'], ['Angel Wings', 'Every fallen feather becomes somebody’s good dream.']],
  ['acc_demonwings', 'back', 5, ['暗夜魔翼', '收起来像披风，张开时遮住半个月亮。'], ['Demon Wings', 'Folded, a cloak. Open, they hide half the moon.']],
  ['acc_wings', 'back', 5, ['流光蝶翼', '向一位好心的精灵借来的。'], ['Fairy Wings', 'Borrowed from a kind fairy.']],
  ['acc_ninetails', 'back', 5, ['九尾月华', '每修行一百年，就多一条。她从不说自己几岁。'], ['Nine Tails', 'One for every hundred years. She never says how old she is.']],
  ['acc_foxtail', 'back', 5, ['云朵狐尾', '说谎的时候，它会先摇起来。'], ['Cloud Fox Tail', 'It starts to sway whenever she tells a fib.']],
  ['acc_cattail', 'back', 4, ['墨猫绫尾', '系着红绫，走到哪儿响到哪儿。'], ['Ribboned Cat Tail', 'A red ribbon, a gold bell, and a mind of its own.']],
  ['acc_stockings', 'legs', 4, ['蕾丝过膝袜', '花纹一路开到裙边，就停住了。'], ['Lace Stockings', 'The flowers climb to the hem, and stop there.']],
  ['acc_ballet', 'legs', 4, ['芭蕾绑带', '缎带绕过脚踝，下一秒就要踮起脚尖。'], ['Ballet Ribbons', 'Satin round the ankle, and she’s up on her toes.']],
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

export const DEFAULT_SCENE = 'scene_palace'

export const categoryOf = (slot: Slot): Category => (slot === 'hair' || slot === 'makeup' || slot === 'dress' || slot === 'shoes' ? slot : 'accessory')

export const CATEGORIES: Category[] = ['dress', 'hair', 'makeup', 'shoes', 'accessory', 'scene', 'effect']
/** The filter row of the accessories: some groups hold pieces that can be worn together, such as glasses and a forehead jewel. */
export const GROUPS = { head: ['head'], clip: ['clip'], face: ['brow', 'mask'], ears: ['ears', 'elf'], neck: ['neck'], hand: ['hand'], back: ['back'], legs: ['legs'] } as const satisfies Record<string, readonly Slot[]>
export type Group = keyof typeof GROUPS

export const EFFECT_NAMES: Record<EffectId, Words> = {
  bubbles: { zh: '透明气泡', en: 'Clear Bubbles' },
  roses: { zh: '白玫瑰花瓣', en: 'White Rose Petals' },
  feathers: { zh: '黑色羽毛', en: 'Black Feathers' },
  foxfire: { zh: '蓝色狐火', en: 'Blue Foxfire' },
  orbit: { zh: '旋转星月环', en: 'Moon & Star Ring' },
  crystals: { zh: '飘落冰晶', en: 'Falling Ice' },
}

/** A look is named after its dress, or after the hair when no dress is worn. */
export const nameOf = (o: Outfit, lang: Lang) => (ITEM.get(o.dress ?? '') ?? ITEM.get(o.hair ?? ''))?.name[lang] ?? TEXT[lang].untitled

/** Looks that were designed as a whole; one tap puts everything on. */
export const SETS: Record<string, { wear: Outfit; scene: string; effect?: EffectId }> = {
  dress_moonfairy: { wear: { hair: 'hair_silver', makeup: 'makeup_icemole', brow: 'acc_moonbrow', back: 'acc_moonback', shoes: 'shoes_glass' }, scene: 'scene_palace', effect: 'orbit' },
  dress_bride: { wear: { hair: 'hair_sunny', makeup: 'makeup_serene', head: 'acc_veil', ears: 'acc_pearlear', hand: 'acc_bouquet', shoes: 'shoes_glass' }, scene: 'scene_hall', effect: 'roses' },
  dress_blackswan: { wear: { hair: 'hair_ink', makeup: 'makeup_frost', head: 'acc_crystal', legs: 'acc_ballet', shoes: 'shoes_midnight' }, scene: 'scene_palace', effect: 'feathers' },
  dress_mermaid: { wear: { hair: 'hair_ice', makeup: 'makeup_teal', head: 'acc_tiara', neck: 'acc_sapphire' }, scene: 'scene_sky', effect: 'bubbles' },
  dress_kitsune: { wear: { hair: 'hair_frost', makeup: 'makeup_goldslit', head: 'acc_foxears', brow: 'acc_huadian', back: 'acc_ninetails' }, scene: 'scene_palace', effect: 'foxfire' },
  dress_sakura: { wear: { hair: 'hair_latte', makeup: 'makeup_tipsy', head: 'acc_garland', hand: 'acc_paperbrella' }, scene: 'scene_school', effect: 'roses' },
  dress_parfait: { wear: { hair: 'hair_sakura', makeup: 'makeup_heart', head: 'acc_bigbow', hand: 'acc_plush', legs: 'acc_stockings', shoes: 'shoes_rose' }, scene: 'scene_garden', effect: 'bubbles' },
  dress_vampire: { wear: { hair: 'hair_wine', makeup: 'makeup_red', mask: 'acc_fairymask', ears: 'acc_crossear' }, scene: 'scene_hall', effect: 'feathers' },
  dress_forest: { wear: { hair: 'hair_mint', makeup: 'makeup_hetero', head: 'acc_antlers', elf: 'acc_elfears', shoes: 'shoes_sandal' }, scene: 'scene_garden' },
  dress_dancer: { wear: { hair: 'hair_ink', makeup: 'makeup_goldslit', brow: 'acc_huadian', shoes: 'shoes_gold' }, scene: 'scene_palace' },
  dress_idol: { wear: { hair: 'hair_bunbun', makeup: 'makeup_star', hand: 'acc_mic', shoes: 'shoes_boots' }, scene: 'scene_hall', effect: 'orbit' },
  dress_rainy: { wear: { hair: 'hair_hime', makeup: 'makeup_natural', mask: 'acc_glasses', hand: 'acc_clearbrella', shoes: 'shoes_loafer' }, scene: 'scene_school' },
}
/** The look the game opens with, and the one it is known by. */
export const SIGNATURE = 'dress_moonfairy'
export const wholeSet = (dress: string): Outfit | undefined => SETS[dress] && { ...SETS[dress].wear, dress }
export const DEFAULT_OUTFIT: Outfit = wholeSet(SIGNATURE)!
/** Hair and a face are always worn; everything else can be taken off. */
export const REQUIRED: Slot[] = ['hair', 'makeup']

/** Where a letter clip sits on each hairstyle: the middle of the clip, in figure pixels. */
const CLIP_AT: Record<string, [x: number, y: number]> = {
  hair_raven: [548, 268], hair_silver: [558, 266], hair_rose: [556, 262], hair_honey: [566, 262], hair_updo: [560, 262], hair_lilac: [556, 266], hair_violet: [566, 262],
  hair_sakura: [570, 262], hair_sunny: [560, 262], hair_ice: [562, 262], hair_hime: [556, 264], hair_latte: [564, 262], hair_wine: [560, 262], hair_bunbun: [570, 262], hair_ink: [574, 258], hair_mint: [562, 264], hair_frost: [568, 258],
}

/** In these sleeves one hand rests a little closer to her, so what it holds moves along (canvas px). */
const HAND_AT: Record<string, Record<string, [number, number]>> = {
  dress_plaid: { acc_fan: [-45, 10] },
  dress_tweed: { acc_lantern: [74, 34] },
  dress_moonfairy: { acc_lantern: [-68, -22], acc_fan: [48, -10], acc_book: [58, -20], acc_bouquet: [52, -10] },
}

/** Held upright in a closed hand: rod and hand go under the clothes, so a cuff or a skirt covers what it should. */
const GRIPPED = new Set(['acc_sword', 'acc_wand', 'acc_staff', 'acc_mic', 'acc_paperbrella', 'acc_clearbrella'])
/** Where that hand comes out of each sleeve (canvas px), and how far the hand itself moves up when the clothes are painted around it (4: the rod too). */
const GRIP_AT: Record<string, [x: number, y: number, up?: number]> = {
  dress_phoenix: [-9, 42], dress_jade: [-6, 45], dress_mage: [-42, 4, 3], dress_tweed: [30, 0], dress_coat: [4, -10], dress_sailor: [26, -34],
  dress_peony: [0, 0, 3], dress_swan: [0, 0, 3], dress_tea: [0, 0, 3],
  dress_moonfairy: [-84, -6], dress_parfait: [0, 0, 3], dress_blackswan: [0, 0, 4], dress_forest: [0, 0, 4], dress_idol: [0, 0, 4],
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
  hair_sakura: [198, 200, 186], hair_sunny: [177, 179, 157], hair_ice: [168, 154, 136], hair_hime: [176, 164, 151], hair_latte: [190, 154, 142], hair_wine: [192, 182, 163], hair_bunbun: [172, 168, 164], hair_ink: [170, 186, 160], hair_mint: [182, 206, 171], hair_frost: [158, 168, 137],
}
/** How much flatter a hairstyle lies than the long black one (canvas px): whatever has no place of its own in the lists above follows from it. */
const sink = (hair: string) => { const [r, l] = TOP_AT[hair] ?? TOP_AT.hair_raven; return (r + l) / 2 - 187 }
const flat = (hair: string) => Math.max(0, sink(hair))
/** Ears and antlers that stand behind the crown of the head: how far each moves towards the middle, and down (canvas px). */
const RISE_AT: Record<string, (hair: string) => [inward: number, down: number]> = {
  acc_bunnyears: (hair) => [10 + flat(hair) * 0.4, 18 + sink(hair)],
  acc_antlers: (hair) => [4 + flat(hair) * 0.3, 18 + sink(hair)],
}
const earsAt = (hair: string) => EARS_AT[hair] ?? [flat(hair), flat(hair) * 0.9]
const hornsAt = (hair: string) => HORNS_AT[hair] ?? [2 + flat(hair) * 0.65, 6 + flat(hair) * 0.55]
const HAT_BY: Record<string, [least: number, share: number]> = { acc_witchhat: [24, 0.27], acc_laurel: [0, 0.55], acc_lotus: [0, 0.36], acc_crystal: [0, 0.5] }
const hatAt = (id: string, hair: string) => HAT_AT[id]?.[hair] ?? (HAT_BY[id] ? HAT_BY[id][0] + flat(hair) * HAT_BY[id][1] : 0)
/** Under gowns this long only the tips of the shoes look out, so every pair reaches down to the same line. */
const TIPS_AT: Record<string, number> = { dress_bride: 1819, dress_peony: 1807, dress_mage: 1809, dress_greek: 1811, dress_kitsune: 1809, dress_moonfairy: 1808, dress_vampire: 1811, dress_sakura: 1807 }
/** Hair that falls over her left side: a single tail goes to the other one. */
const TAIL_RIGHT = new Set(['hair_violet'])

export function layersFor(outfit: Outfit): LayerDef[] {
  const hair = outfit.hair ?? '', [cx, cy] = CLIP_AT[hair] ?? CLIP_AT.hair_raven
  const place = (id: string): LayerDef[] => {
    const { layers = [], alt } = ITEM.get(id) ?? {}
    // A closed hand takes the place of the open one painted with the gown, and shows the bit of skirt behind it.
    if (id === outfit.dress) return layers.filter((l) => l.tag !== (GRIPPED.has(outfit.hand ?? '') ? 'open' : 'fill'))
    // Stockings and ribbons are drawn once for every pair of shoes, over whatever leg those leave bare.
    if (id === outfit.legs) return layers.filter((l) => l.tag === `on_${outfit.shoes?.slice(6) ?? 'bare'}`)
    const tips = id === outfit.shoes && TIPS_AT[outfit.dress ?? '']
    if (tips) return layers.map((l) => ({ ...l, y: Math.max(l.y, tips - l.h) }))
    if (id === outfit.clip) return layers.map((l) => ({ ...l, x: cx - l.w / 2, y: cy - l.h / 2 }))
    const held = id === outfit.hand && HAND_AT[outfit.dress ?? '']?.[id]
    if (held) return layers.map((l) => ({ ...l, x: l.x + held[0], y: l.y + held[1] }))
    const grip = GRIPPED.has(id) && GRIP_AT[outfit.dress ?? '']
    if (grip) return layers.map((l) => ({ ...l, x: l.x + grip[0], y: l.y + grip[1], z: l.z + (l.hides || (grip[2] === 4 && l.z > 20) ? grip[2] ?? 0 : 0) }))
    const ears = FUR_EARS.has(id) ? earsAt(hair) : id === 'acc_horns' ? hornsAt(hair) : RISE_AT[id]?.(hair)
    if (ears) return layers.map((l, i) => ({ ...l, x: l.x + (i ? -ears[0] : ears[0]), y: l.y + ears[1] }))
    const down = hatAt(id, hair)
    if (down) return layers.map((l) => ({ ...l, y: l.y + down }))
    const top = TOP_AT[hair] ?? TOP_AT.hair_raven
    if (id === 'acc_spring') return layers.map((l, i) => ({ ...l, y: l.y + top[i] - 156 }))
    if (id === 'acc_clover') return layers.map((l) => ({ ...l, x: l.x - (hair === 'hair_violet' ? 34 : 0), y: l.y + top[2] - 157 }))
    if (id === 'acc_bigbow') return layers.map((l) => ({ ...l, y: l.y + top[2] - 116 }))
    if (id === 'acc_halo') return layers.map((l) => ({ ...l, y: l.y + (hair === 'hair_violet' ? 84 : top[2]) - 165 }))
    return alt && TAIL_RIGHT.has(hair) ? alt : layers
  }
  return [...BODY, ...Object.values(outfit).flatMap((id) => (id ? place(id) : []))]
}
