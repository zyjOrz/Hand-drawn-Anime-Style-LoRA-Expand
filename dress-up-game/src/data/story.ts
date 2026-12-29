import type { Words } from '../i18n'
import type { Outfit } from './items'
import { extrasOf, huesOf, type Rule, type Theme } from './style'

export type Lead = 'adrian' | 'yun' | 'julian'
/** Who speaks: the narrator, him, or her own thoughts and words. */
export interface Line { by: 'n' | 'he' | 'me'; text: Words }
export interface Ending { title: Words; lines: Line[] }
export interface Stage {
  id: string
  title: Words
  theme: Theme
  rules: Rule[]
  intro: Line[]
  /** best for S, good for A and B, miss for C */
  best: Ending
  good: Ending
  miss: Ending
  /** near: the scene is about something small in her hair, so the view moves in */
  secret: Ending & { clue: Words; when: (o: Outfit) => boolean; near?: boolean }
}
export interface Chapter { id: string; scene: string; lead: Lead; title: Words; stages: Stage[] }

export const LEADS: Record<Lead, Words> = {
  adrian: { zh: 'Adrian', en: 'Adrian' },
  yun: { zh: '云深', en: 'Yunshen' },
  julian: { zh: 'Julian', en: 'Julian' },
}

const w = (zh: string, en: string): Words => ({ zh, en })
const n = (zh: string, en: string): Line => ({ by: 'n', text: { zh, en } })
const h = (zh: string, en: string): Line => ({ by: 'he', text: { zh, en } })
const m = (zh: string, en: string): Line => ({ by: 'me', text: { zh, en } })

const ROSES = ['hair_rose', 'dress_tea', 'shoes_rose', 'acc_choker', 'acc_garland']
const wears = (o: Outfit, ids: string[]) => Object.values(o).some((id) => id && ids.includes(id))

export const CHAPTERS: Chapter[] = [
  {
    id: 'garden', scene: 'scene_garden', lead: 'adrian', title: w('紫藤花庭', 'Wisteria Court'),
    stages: [
      {
        id: 'g1', title: w('一封请柬', 'An Invitation'), theme: ['fresh', 'sweet'],
        rules: [
          { label: w('发间戴一件小东西', 'Something in her hair'), ok: (o) => !!(o.head || o.clip) },
          { label: w('只化淡妆（原版）', 'Bare, natural makeup'), ok: (o) => o.makeup === 'makeup_natural' },
        ],
        intro: [
          n('清晨，门缝里塞进一封请柬，信封上沾着花粉。', 'At dawn an invitation slips under your door, the envelope dusted with pollen.'),
          h('“紫藤开了。今天下午，来花庭喝杯茶吗？”', '“The wisteria is out. Tea in the court this afternoon?”'),
          n('署名是 Adrian，那个搬来画花的人。你已经偷偷看了他一整个春天。', 'It’s from Adrian, the painter who came for the flowers. You’ve spent all spring pretending not to watch him.'),
          n('整封信都写得很潦草，只有名字开头的 A，他描了两遍。', 'The whole note is a scrawl, except for the A in his name. He went over that letter twice.'),
          m('（穿得清爽一点吧。太隆重，他会知道我准备了多久。）', '(Something light. Too grand, and he’ll know how long I took.)'),
        ],
        best: { title: w('他忘了倒茶', 'He Forgot the Tea'), lines: [
          n('茶水漫过了杯沿，Adrian 才回过神来。', 'The cup is overflowing before Adrian looks down.'),
          h('“抱歉。我刚才在想，今年的紫藤，好像开输了。”', '“Sorry. I was just thinking the wisteria has lost this year.”'),
          n('他递来的餐巾上，画着一个侧脸。是你。', 'There’s a profile sketched on the napkin he hands you. It’s yours.'),
        ] },
        good: { title: w('第二块松饼', 'The Second Scone'), lines: [
          n('你们从天气聊到松饼，又从松饼聊回天气。', 'You talk your way from the weather to the scones, and back to the weather.'),
          h('“下次……还是这个时间？”', '“Same time… next time?”'),
        ] },
        miss: { title: w('蜜蜂的下午', 'Afternoon of the Bee'), lines: [
          n('一只蜜蜂对你的打扮很有意见，追着你绕了凉亭三圈。', 'A bee takes issue with your outfit and chases you round the gazebo three times.'),
          h('“要不……我们改天？”他忍笑忍得很辛苦。', '“Perhaps… another day?” He’s trying very hard not to laugh.'),
        ] },
        secret: {
          title: w('自作多情', 'Reading Into It'), clue: w('整封信都很潦草，只有一个字母，他描了两遍。', 'The whole note was a scrawl, except for one letter he went over twice.'),
          when: (o) => o.clip === 'clip_a', near: true,
          lines: [
            n('Adrian 的目光停在你的发间，半天没有挪开。', 'Adrian’s eyes stop at your hair and stay there.'),
            h('“你头发上那个是 A 吗？我可以自作多情一下吗？”', '“Is that an A in your hair? Should I be reading into that?”'),
            m('“……也可能是 Afternoon tea 的 A。”', '“It could be A for afternoon tea.”'),
            h('“那从今天起，我每天下午都要喝茶。”', '“Then I’ll be needing tea every afternoon from now on.”'),
            n('他的耳朵，红得比点心上的草莓还快。', 'His ears go red faster than the strawberries on the tray.'),
          ],
        },
      },
      {
        id: 'g2', title: w('雨后的紫', 'Purple After Rain'), theme: ['dreamy', 'romantic'],
        rules: [
          { label: w('身上有一处紫色', 'A touch of purple'), ok: (o) => huesOf(o).has('purple') },
          { label: w('空着手，他要牵你跨过水洼', 'Hands free: there are puddles to cross'), ok: (o) => !o.hand },
        ],
        intro: [
          n('雨停了，整座花庭都在滴水。Adrian 对着一张空白的画布发愁。', 'The rain has stopped and the whole court is dripping. Adrian is frowning at an empty canvas.'),
          h('“紫色颜料，只剩最后一管了。”', '“I’m down to my last tube of purple.”'),
          h('“我想把它用在一个人身上。最好让我分不清，哪里是花，哪里是她。”', '“I want to spend it on one person. Someone I can’t tell from the flowers.”'),
          n('他看了看你的头发，又看了看你的裙子和眼睛，飞快地低下头去削铅笔。', 'He looks at your hair, your dress, your eyes, then becomes very busy sharpening a pencil.'),
          m('（那就去做他画里的一场梦吧。）', '(Then I’ll be the dream in his painting.)'),
        ],
        best: { title: w('画里没有花', 'No Flowers in It'), lines: [
          n('画好了。画布上没有紫藤，只有你。', 'The painting is done. There’s no wisteria in it, only you.'),
          h('“花年年都开。我想先画会走的那个。”', '“Flowers come back every year. I started with the one who might leave.”'),
        ] },
        good: { title: w('没干的颜料', 'Wet Paint'), lines: [
          n('他画了一下午，你的鼻尖也沾上了一点紫。', 'He paints all afternoon, and you end up with purple on your nose.'),
          h('“别擦。这样……挺好看的。”', '“Leave it. It… suits you.”'),
        ] },
        miss: { title: w('一幅好风景', 'A Fine Landscape'), lines: [
          n('他客气地画完了一整幅风景。你在右下角，大约两厘米高。', 'He politely finishes a landscape. You’re in the bottom right corner, about an inch tall.'),
          h('“下次，我站近一点画。”', '“I’ll stand closer next time.”'),
        ] },
        secret: {
          title: w('最后一管紫', 'The Last Tube of Purple'), clue: w('“让我分不清，哪里是花，哪里是她。”头发、裙子、眼睛，他都看了一遍。', '“Someone I can’t tell from the flowers.” He looked at your hair, your dress and your eyes.'),
          when: (o) => (o.hair === 'hair_violet' || o.hair === 'hair_lilac') && o.dress === 'dress_lavender' && o.makeup === 'makeup_violet',
          lines: [
            n('你从花架下走过。Adrian 举着画笔，忽然找不到你了。', 'You walk beneath the arbor and Adrian, brush in hand, loses sight of you.'),
            h('“……等一下，你在哪里？”', '“Wait. Where did you go?”'),
            n('风停了。所有的紫藤都静下来，只有一串还在动，朝他走了过来。', 'The wind drops and the wisteria hangs still. All but one, which walks right up to him.'),
            h('“颜料用完了。”他放下笔，“不画了，我想用眼睛看。”', '“I’m out of purple.” He puts the brush down. “No more painting. I’d rather just look.”'),
          ],
        },
      },
      {
        id: 'g3', title: w('花期最后一天', 'The Last Day of Bloom'), theme: ['romantic', 'sweet'],
        rules: [
          { label: w('穿戴一点粉色', 'Something pink'), ok: (o) => huesOf(o).has('pink') },
          { label: w('戴上耳饰，让他听见你来', 'Earrings, so he hears you coming'), ok: (o) => !!o.ears },
        ],
        intro: [
          n('紫藤一夜落了大半。这次寄来的是明信片：他下周就要去北方了。', 'Half the wisteria fell overnight. This time it’s a postcard: he leaves for the north next week.'),
          h('“花期最后一天，陪我走完这条花廊，好吗？”', '“It’s the last day of the bloom. Walk the arbor with me?”'),
          h('“我外婆说过，大白天还提着灯的人，不是怕黑。”', '“My grandmother used to say that people who carry a lantern in broad daylight aren’t afraid of the dark.”'),
          m('“那是为了什么？”', '“Then what is it for?”'),
          n('他笑了笑，没有回答。', 'He only smiles.'),
        ],
        best: { title: w('北方没有紫藤', 'No Wisteria Up North'), lines: [
          n('走到花廊尽头，他没有停，牵着你又走了回来。', 'At the end of the arbor he doesn’t stop. He takes your hand and turns back.'),
          h('“我把票退了。北方没有紫藤，也没有你。”', '“I returned the ticket. There’s no wisteria up north, and no you.”'),
        ] },
        good: { title: w('一片花瓣', 'One Petal'), lines: [
          n('他把一片花瓣，夹进了你的书里。', 'He presses a petal between the pages of your book.'),
          h('“等它干透的那天，我就回来。”', '“I’ll be back by the time it dries.”'),
        ] },
        miss: { title: w('一张纸条', 'Only a Note'), lines: [
          n('你换衣服换得太久。花廊尽头，只剩下一张纸条。', 'You took too long getting dressed. At the end of the arbor there’s only a note.'),
          h('“火车不等人。但是我可以再约你一次。”', '“Trains don’t wait. I do. Let me ask you again.”'),
        ] },
        secret: {
          title: w('白日提灯', 'A Lantern at Noon'), clue: w('“大白天还提着灯的人，不是怕黑。”', '“People who carry a lantern in broad daylight aren’t afraid of the dark.”'),
          when: (o) => o.hand === 'acc_lantern',
          lines: [
            n('阳光很好。你提着一盏亮着的灯，从花廊那头走来。', 'Bright sunshine, and you come down the arbor carrying a lit lantern.'),
            n('Adrian 手里的行李箱，“咚”地落在了地上。', 'Adrian’s suitcase hits the ground.'),
            h('“外婆说，那是在找一个人。”', '“She said it means they’re looking for someone.”'),
            m('“嗯。找到了。”', '“I was. Found him.”'),
            h('“北方太远了。我们从松饼开始，慢慢聊，好吗？”', '“The north can wait. Shall we start again, from the scones?”'),
          ],
        },
      },
    ],
  },
  {
    id: 'palace', scene: 'scene_palace', lead: 'yun', title: w('月照宫台', 'Moonlit Palace'),
    stages: [
      {
        id: 'p1', title: w('月宴', 'The Moon Banquet'), theme: ['classical', 'regal'],
        rules: [
          { label: w('把长发束起来，这是宫里的规矩', 'Hair up, as the court requires'), ok: (o) => o.hair === 'hair_updo' || o.hair === 'hair_violet' },
          { label: w('有一点红或金', 'A touch of red or gold'), ok: (o) => huesOf(o).has('red') || huesOf(o).has('gold') },
        ],
        intro: [
          n('宫里设宴赏月，满殿朱红鎏金，人人都在看月亮。', 'The court has gathered to admire the moon. The hall is all red and gold, and everyone is looking up.'),
          n('只有司天监的星官云深，隔着人群，看着门口。', 'Everyone but Yunshen, the court astronomer, who is watching the door.'),
          h('“满殿的红，我一张脸也记不住。”', '“So much red tonight. I couldn’t tell you a single face.”'),
          h('“小时候下雨，柳树下有个人借过我一把伞。我只记得，她一身青绿，耳边叮当响。”', '“When I was a boy, a girl lent me her umbrella under the willows. I only remember green, and something chiming at her ears.”'),
          m('（……那把伞，我找了好多年。）', '(…I’ve been looking for that umbrella for years.)'),
        ],
        best: { title: w('今夜有月，没看', 'There Was a Moon'), lines: [
          n('你走进来的时候，乐师弹错了一个音。', 'You walk in, and one of the musicians misses a note.'),
          h('“明日的天象记录，我大概只能写：今夜有月，没看。”', '“For tonight’s record I can only write: there was a moon. I didn’t look.”'),
        ] },
        good: { title: w('一盏桂花酿', 'Osmanthus Wine'), lines: [
          n('他隔着三张案几，朝你举了举杯。', 'From three tables away, he raises his cup to you.'),
          h('“观星台的门，子时以后不上锁。”', '“The star terrace is never locked after midnight.”'),
        ] },
        miss: { title: w('礼官的咳嗽', 'The Usher’s Cough'), lines: [
          n('礼官看了你一眼，咳了一声，又咳了一声。', 'The usher looks at you and coughs. Then he coughs again.'),
          n('你被安排在柱子后面。月亮很好，柱子也很好。', 'You’re seated behind a pillar. The moon is lovely. So is the pillar.'),
        ] },
        secret: {
          title: w('借伞的人', 'The Girl with the Umbrella'), clue: w('“满殿的红，我一张脸也记不住。我只记得，她一身青绿，耳边叮当响。”', '“So much red tonight. I only remember green, and something chiming at her ears.”'),
          when: (o) => o.dress === 'dress_jade' && o.ears === 'acc_jadeear',
          lines: [
            n('一片朱红里，你一身青绿，耳边的玉穗轻轻响了一声。', 'Through all that red you come in willow green, jade chiming softly at your ears.'),
            n('云深手里的杯子，停在了半空。', 'Yunshen’s cup stops halfway to his lips.'),
            h('“……伞，我一直带着。”', '“…I still have your umbrella.”'),
            m('“都多少年了。”', '“That was years ago.”'),
            h('“嗯。所以每逢阴天，我都格外高兴。”', '“It was. I’ve been glad of every cloudy day since.”'),
          ],
        },
      },
      {
        id: 'p2', title: w('观星台', 'The Star Terrace'), theme: ['mystic', 'dreamy'],
        rules: [
          { label: w('穿一条夜色的裙子（蓝或紫）', 'A dress the color of night: blue or purple'), ok: (o) => o.dress === 'dress_midnight' || o.dress === 'dress_lavender' },
          { label: w('别提灯，会惊走星星', 'No lantern: it scares the stars'), ok: (o) => o.hand !== 'acc_lantern' },
        ],
        intro: [
          n('子时。观星台上风很大，星图铺了一地。', 'Midnight on the star terrace. The wind is up and there are star charts all over the floor.'),
          h('“灯灭了才看得见。你穿得像夜色一点，星星就不会躲你。”', '“They only come out in the dark. Dress like the night and they won’t shy away.”'),
          n('他指着图上一颗没有名字的星。旁边有个小小的记号，像一条路，走着走着，分成了两条。', 'He points to a star without a name. Beside it is a small mark, like one road that splits into two.'),
          m('“这是什么字？”', '“What does it say?”'),
          h('“不是字，是西洋星表里的一个字母。”他把图卷了起来，卷得有点急。', '“It’s only a letter, from a foreign star atlas.” He rolls up the chart, a little too fast.'),
        ],
        best: { title: w('第一千零一颗', 'The Thousand and First'), lines: [
          n('他吹灭了最后一盏灯。整条银河，落在了你的裙摆上。', 'He blows out the last lamp, and the whole Milky Way settles on your hem.'),
          h('“我数到一千颗了。没想到还有一颗，会自己走上来。”', '“I’d counted a thousand. I didn’t expect another one to climb the stairs.”'),
        ] },
        good: { title: w('披风', 'The Cloak'), lines: [
          n('夜里凉。他把披风让给了你，自己打了三个喷嚏。', 'The night is cold. He gives you his cloak, then sneezes three times.'),
          h('“没事。星官都这样。”', '“It’s nothing. Astronomers do this.”'),
        ] },
        miss: { title: w('多云', 'Overcast'), lines: [
          n('云来了。你们对着一片漆黑，认真地看了一个时辰。', 'The clouds roll in. The two of you study a pitch-black sky for an hour.'),
          h('“……至少，今晚很安静。”', '“…It’s peaceful, at least.”'),
        ] },
        secret: {
          title: w('那颗星的名字', 'The Name of the Star'), clue: w('一颗没有名字的星，旁边画着一条路，走着走着，分成了两条。', 'Beside a star without a name: one road that splits into two.'),
          when: (o) => o.clip === 'clip_y', near: true,
          lines: [
            n('云深看见你发间的那枚字母，手里的笔掉在了星图上。', 'Yunshen sees the letter in your hair and drops his brush on the chart.'),
            h('“你……认得这个记号？”', '“You… can read that mark?”'),
            m('“是 Y。云深的第一个字母。”', '“It’s a Y. The first letter of Yunshen.”'),
            h('“也是 You 的。”他的声音很轻，“西洋话里，就是‘你’。”', '“And of ‘you’,” he says quietly.'),
            h('“我画的时候，想的是第二个。”', '“That was the one I had in mind.”'),
          ],
        },
      },
      {
        id: 'p3', title: w('写给月亮的信', 'A Letter to the Moon'), theme: ['elegant', 'mystic'],
        rules: [
          { label: w('身上有一抹白', 'Something white'), ok: (o) => huesOf(o).has('white') },
          { label: w('饰品最多两件，别抢了月光', 'Two extras at most: don’t outshine the moon'), ok: (o) => extrasOf(o).length <= 2 },
        ],
        intro: [
          n('他明早就要随船去南方测星。临行前夜，月亮圆得很不懂事。', 'He sails south in the morning to chart new stars. Tonight the moon is tactlessly full.'),
          h('“小时候，我给月亮写过信，请它下来坐坐。”', '“When I was little I wrote to the moon and asked it to come down and sit with me.”'),
          h('“我猜它一身白羽，头发也是银的，踩着水晶一样的步子。”', '“I imagined it in white feathers, with silver hair and steps like crystal.”'),
          m('“它回信了吗？”', '“Did it ever write back?”'),
          h('“还没有。”', '“Not yet.”'),
        ],
        best: { title: w('今天的潮水不对', 'The Wrong Tide'), lines: [
          n('你们在台阶上坐到天亮。船老大派人来催了三次。', 'You sit on the steps until dawn. The captain sends for him three times.'),
          h('“告诉他，今天的潮水不对。”', '“Tell him the tide is wrong today.”'),
        ] },
        good: { title: w('半张星图', 'Half a Star Chart'), lines: [
          n('他把星图裁成两半，一半给了你。', 'He cuts the star chart in two and gives you half.'),
          h('“拼起来的那天，我就回来了。”', '“The day they’re whole again, I’ll be home.”'),
        ] },
        miss: { title: w('晕船药', 'For Seasickness'), lines: [
          n('你准备了很多话，最后只递出去一包晕船药。', 'You had a whole speech ready. What you hand him is a packet of seasickness pills.'),
          h('“……很实用。谢谢。”', '“…Very practical. Thank you.”'),
        ] },
        secret: {
          title: w('月亮下了台阶', 'The Moon Came Down'), clue: w('“我猜它一身白羽，头发也是银的，踩着水晶一样的步子。”', '“I imagined it in white feathers, with silver hair and steps like crystal.”'),
          when: (o) => o.hair === 'hair_silver' && o.dress === 'dress_swan' && o.shoes === 'shoes_glass',
          lines: [
            n('月光一级一级，走下了台阶。银发，白羽，水晶鞋。', 'Moonlight comes down the steps, one by one. Silver hair, white feathers, crystal shoes.'),
            n('云深站了起来，像个等了很久的孩子。', 'Yunshen gets to his feet like a child who has waited a very long time.'),
            h('“……信，你收到了？”', '“…You got my letter?”'),
            m('“收到了。路有点远，走了二十年。”', '“I did. It’s a long way. It took me twenty years.”'),
            h('“那就别急着回去。”', '“Then don’t hurry back.”'),
          ],
        },
      },
    ],
  },
  {
    id: 'hall', scene: 'scene_hall', lead: 'julian', title: w('玫瑰舞厅', 'Rose Ballroom'),
    stages: [
      {
        id: 'b1', title: w('假面茶舞', 'Masquerade Matinee'), theme: ['romantic', 'mystic'],
        rules: [
          { label: w('换个妆面，别让他认出来', 'Colored makeup, so he won’t know you'), ok: (o) => !!o.makeup && o.makeup !== 'makeup_natural' },
          { label: w('颈间有点缀', 'Something at the neck'), ok: (o) => !!o.neck },
        ],
        intro: [
          n('下午三点，玫瑰舞厅的假面茶舞。请柬上写着：“不许认出任何人。”', 'Three in the afternoon, a masquerade in the Rose Ballroom. The card says: “No one may be recognized.”'),
          h('“我是今天的琴师，Julian。规矩是我定的，可我每次都犯规。”', '“I’m Julian, today’s pianist. I made that rule, and I break it every time.”'),
          h('“面具没有用。真正聪明的人，只露一双红色的眼睛，其余的，都藏在一阵风后面。”', '“Masks don’t work. The clever ones show you a pair of red eyes, and hide the rest behind a little breeze.”'),
          m('（一阵风……自己扇出来的那种？）', '(A breeze… the kind you make yourself?)'),
        ],
        best: { title: w('弹错三次', 'Three Wrong Notes'), lines: [
          n('你经过钢琴的时候，圆舞曲忽然慢了半拍。', 'As you pass the piano, the waltz drops half a beat.'),
          h('“我没有认出你。”他说，“我只是弹错了三次。”', '“I didn’t recognize you,” he says. “I just played three wrong notes.”'),
        ] },
        good: { title: w('帮我按住这个键', 'Hold This Key'), lines: [
          h('“会弹琴吗？帮我按住这个键就好。”', '“Do you play? Just hold this key for me.”'),
          n('你按着那个键，按了整整一支曲子。', 'You hold that one key for the entire piece.'),
        ] },
        miss: { title: w('衣帽间', 'The Cloakroom'), lines: [
          n('三位客人把你认成了衣帽间的管理员。你收到了四件大衣。', 'Three guests take you for the cloakroom attendant. You are now holding four coats.'),
          h('“……也算是一种伪装。”', '“…As disguises go, it works.”'),
        ] },
        secret: {
          title: w('扇子后面', 'Behind the Fan'), clue: w('“只露一双红色的眼睛，其余的，都藏在一阵风后面。”', '“They show you a pair of red eyes, and hide the rest behind a little breeze.”'),
          when: (o) => o.hand === 'acc_fan' && o.makeup === 'makeup_red',
          lines: [
            n('你展开折扇，遮住半张脸，只留下一双红色的眼睛。', 'You open the fan across your face and leave only a pair of red eyes.'),
            n('琴声停了。整个舞厅都在看他，他只看着你。', 'The piano stops. The whole room looks at him. He is only looking at you.'),
            h('“糟了。”他笑起来，“这下，我真的认不出你是谁。”', '“Oh dear,” he laughs. “Now I really can’t tell who you are.”'),
            h('“所以，能不能请你亲口告诉我？就从名字开始。”', '“So you’ll have to tell me yourself. We could start with your name.”'),
          ],
        },
      },
      {
        id: 'b2', title: w('黄昏圆舞', 'Golden Hour Waltz'), theme: ['elegant', 'regal'],
        rules: [
          { label: w('穿一双能跳舞的鞋', 'Shoes fit for dancing'), ok: (o) => !!o.shoes },
          { label: w('空着手，好让他牵', 'Hands free, so he can take one'), ok: (o) => !o.hand },
        ],
        intro: [
          n('宾客都散了，阳光斜斜地铺满地板。Julian 没有合上琴盖。', 'The guests have gone and the light lies long across the floor. Julian hasn’t closed the piano.'),
          h('“还剩最后一支圆舞曲，没人跳，太可惜了。”', '“There’s one waltz left. It would be a shame to waste it.”'),
          h('“不过我这辈子跳得最好的一次，是在半夜的厨房里。地砖冰凉。”', '“Though the best I ever danced was in a kitchen, at midnight. The tiles were freezing.”'),
          m('“穿着拖鞋跳？”', '“In slippers?”'),
          h('“拖鞋早就踢飞了。”', '“I’d kicked those off.”'),
        ],
        best: { title: w('曲子早就停了', 'The Music Had Stopped'), lines: [
          n('曲子早就停了，谁也没有提。', 'The music ended a while ago. Neither of you mentions it.'),
          h('“再转一圈。就一圈。”他已经说了四遍。', '“One more turn. Just one.” It’s the fourth time he’s said so.'),
        ] },
        good: { title: w('他还欠一次', 'He Owes You One'), lines: [
          n('你踩了他一次，他踩了你两次。算下来，他还欠一次。', 'You step on his toes once, he steps on yours twice. By your count he owes you one.'),
          h('“下周，来讨？”', '“Come and collect it next week?”'),
        ] },
        miss: { title: w('刚打过蜡', 'Freshly Waxed'), lines: [
          n('地板刚打过蜡。你滑出去的姿势，据说很有创意。', 'The floor has just been waxed. Your exit is later described as inventive.'),
          h('“我保证，没有别人看见。”他咬着嘴唇。', '“I promise nobody else saw,” he says, biting his lip.'),
        ] },
        secret: {
          title: w('厨房圆舞曲', 'The Kitchen Waltz'), clue: w('他跳得最好的一次，地砖冰凉，拖鞋早就踢飞了。', 'The best he ever danced, the tiles were freezing and his slippers were long gone.'),
          when: (o) => !o.shoes,
          lines: [
            n('你把鞋留在门口，赤着脚，踩进那片夕阳里。', 'You leave your shoes at the door and step barefoot into the sunlight.'),
            n('Julian 愣了一下，弯下腰，开始解自己的鞋带。', 'Julian stares. Then he bends down and starts untying his own.'),
            h('“地板很凉。”', '“The floor’s cold.”'),
            m('“那就别停下来。”', '“Then we’d better not stop.”'),
            h('“我要改口。”他说，“这一次，才是最好的一次。”', '“I take it back,” he says. “This is the best one.”'),
          ],
        },
      },
      {
        id: 'b3', title: w('第七封信', 'The Seventh Letter'), theme: ['regal', 'romantic'],
        rules: [
          { label: w('戴一顶冠冕或凤钗，够隆重', 'A crown: it’s an occasion'), ok: (o) => o.head === 'acc_tiara' || o.head === 'acc_phoenixpin' },
          { label: w('带着一朵玫瑰', 'A rose somewhere on her'), ok: (o) => wears(o, ROSES) },
        ],
        intro: [
          n('天刚亮，舞厅里只有你和一架琴。谱架上，放着他这个月写给你的七封信。', 'Daybreak. The ballroom is empty except for you and a piano. On the stand are the seven letters he’s sent you this month.'),
          n('每一封的最后，都有一个小小的叉。你一直以为，是他写错了划掉的。', 'Every one ends with a tiny cross. You always assumed he was striking out a mistake.'),
          h('“今天有个问题想问你。穿得隆重一点吧，我会很紧张。”', '“There’s something I want to ask you today. Dress up, please. I’m going to be nervous.”'),
          m('“那个叉，到底是什么意思？”', '“And what does the little cross mean?”'),
          n('他没有说话，把琴谱拿倒了。', 'He says nothing. He’s holding his music upside down.'),
        ],
        best: { title: w('曲名', 'The Title'), lines: [
          n('他弹完最后一个音，翻开扉页。曲名那一行，写着你的名字。', 'He plays the last note and turns to the title page. Your name is on it.'),
          h('“我想问的是……你愿意听我弹一辈子吗？”', '“What I wanted to ask is… would you listen to me play for the rest of our lives?”'),
        ] },
        good: { title: w('还差一个结尾', 'It Needs an Ending'), lines: [
          h('“这首曲子，还差一个结尾。”', '“It still needs an ending.”'),
          n('他看着你，好像一点也不着急。', 'He looks at you as though there’s no hurry at all.'),
        ] },
        miss: { title: w('琴盖', 'The Piano Lid'), lines: [
          n('他太紧张，琴盖夹到了手指。你们找了一早上的冰块。', 'He’s so nervous he shuts the lid on his fingers. You spend the morning looking for ice.'),
          h('“问题……下次再问。”', '“I’ll ask you… next time.”'),
        ] },
        secret: {
          title: w('x 的意思', 'What the x Means'), clue: w('七封信的最后，都有一个小小的叉。', 'Seven letters, and every one ends with a tiny cross.'),
          when: (o) => o.clip === 'clip_x', near: true,
          lines: [
            n('你低下头，让他看清发间的那枚 X。', 'You tilt your head so he can see the X in your hair.'),
            n('Julian 的脸，从领结一路红到了耳尖。', 'Julian turns pink from his collar to the tips of his ears.'),
            h('“你……知道它是什么意思了？”', '“You… know what it means now?”'),
            m('“信的最后画一个 x，就是一个吻。你欠了我七个。”', '“An x at the end of a letter is a kiss. You owe me seven.”'),
            h('“那我，从今天开始还。”', '“Then I’d better start today.”'),
          ],
        },
      },
    ],
  },
]

export const STAGES = CHAPTERS.flatMap((c) => c.stages.map((s, i) => ({ ...s, chapter: c, step: i })))
export type FullStage = (typeof STAGES)[number]
