import type { Lang, Words } from '../i18n'
import { ITEM } from './items'
import { extrasOf, gradeOf, huesOf, score, type Rule, type Score, type Theme } from './style'
import type { Outfit } from './items'

export interface Daily { date: string; title: Words; theme: Theme; scene: string; limit: Rule }

const w = (zh: string, en: string): Words => ({ zh, en })
const TOPICS: [title: Words, theme: Theme, scene: string][] = [
  [w('月亮请了病假，今晚你顶班', 'The moon called in sick. You’re covering tonight'), ['mystic', 'elegant'], 'scene_palace'],
  [w('在逃公主的下午茶', 'A runaway princess stops for tea'), ['sweet', 'regal'], 'scene_garden'],
  [w('体面地出席前任的婚礼', 'Your ex’s wedding, with dignity'), ['elegant', 'regal'], 'scene_hall'],
  [w('被花园选为年度代言人', 'The garden’s spokesperson of the year'), ['fresh', 'romantic'], 'scene_garden'],
  [w('穿越进宫，第一天上班', 'First day on the job at court'), ['classical', 'regal'], 'scene_palace'],
  [w('情书只写了一半', 'Halfway through a love letter'), ['romantic', 'sweet'], 'scene_hall'],
  [w('精灵的年终总结会', 'The fairies’ year-end review'), ['dreamy', 'fresh'], 'scene_garden'],
  [w('深夜图书馆的神秘读者', 'The midnight library’s strangest reader'), ['mystic', 'classical'], 'scene_palace'],
  [w('一朵很贵的花', 'A very expensive flower'), ['regal', 'romantic'], 'scene_hall'],
  [w('第一次去见他的妈妈', 'Meeting his mother for the first time'), ['elegant', 'sweet'], 'scene_garden'],
  [w('偷偷溜出宫看花灯', 'Sneaking out to see the lanterns'), ['classical', 'romantic'], 'scene_palace'],
  [w('梦见自己在跳舞', 'You dreamed you were dancing'), ['dreamy', 'elegant'], 'scene_hall'],
  [w('这个月第三次“偶遇”他', 'Third time you’ve “run into” him this month'), ['sweet', 'fresh'], 'scene_garden'],
  [w('初雪夜的第一次约会', 'A first date on the night of first snow'), ['modern', 'romantic'], 'scene_snow'],
  [w('狐狸说，她只是路过', 'The fox says she’s only passing through'), ['mystic', 'sweet'], 'scene_palace'],
  [w('周末出门，被街拍了三次', 'One walk, three street photographers'), ['modern', 'elegant'], 'scene_snow'],
  [w('天使请假，恶魔来替班', 'The angel is off today. Her demon friend is covering'), ['dreamy', 'mystic'], 'scene_sky'],
  [w('放学后，故意绕了远路', 'The long way home after class'), ['modern', 'sweet'], 'scene_school'],
  [w('众神的茶会缺一位客人', 'The gods are one guest short for tea'), ['classical', 'elegant'], 'scene_sky'],
]
const five = (o: Outfit) => Object.values(o).some((id) => id && ITEM.get(id)?.stars === 5)
const quiet = (o: Outfit) => [...huesOf(o)].filter((h) => h !== 'white' && h !== 'black').length
const LIMITS: ((letter: string) => Rule)[] = [
  () => ({ label: w('不穿任何五星单品', 'No five-star pieces'), ok: (o) => !five(o) }),
  () => ({ label: w('全程光脚', 'Barefoot the whole time'), ok: (o) => !o.shoes && o.legs !== 'acc_stockings' }),
  (c) => ({ label: w(`戴上今天的幸运字母 ${c}`, `Wear today’s lucky letter: ${c}`), ok: (o) => o.clip === `clip_${c.toLowerCase()}` }),
  () => ({ label: w('饰品最多两件', 'Two extras at most'), ok: (o) => extrasOf(o).length <= 2 }),
  () => ({ label: w('不能用原版妆面', 'Any makeup except the original'), ok: (o) => o.makeup !== 'makeup_natural' }),
  () => ({ label: w('身上不能有粉色', 'Nothing pink'), ok: (o) => !huesOf(o).has('pink') }),
  () => ({ label: w('手里必须拿着东西', 'She must be holding something'), ok: (o) => !!o.hand }),
  () => ({ label: w('全身最多两种颜色（黑白不算）', 'Two colors at most (black and white are free)'), ok: (o) => quiet(o) <= 2 }),
  () => ({ label: w('背后带着羽翼、尾巴或弯月', 'Wings, a tail or the moon behind her'), ok: (o) => !!o.back }),
  () => ({ label: w('头上什么都不戴', 'Nothing on her head'), ok: (o) => !o.head && !o.clip }),
  () => ({ label: w('不戴耳饰和颈饰', 'No earrings, no necklace'), ok: (o) => !o.ears && !o.elf && !o.neck }),
]
export const TOPIC_COUNT = TOPICS.length
export const LIMIT_COUNT = LIMITS.length

export const dayKey = (d = new Date()) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
const dayNumber = (key: string) => Math.round(Date.parse(`${key}T00:00:00Z`) / 864e5)

/** Pairings in which nobody could reach an S; those days take the next limit instead. */
const UNFAIR = new Set(['1/1', '5/5', '8/0'])

/** 19 topics and 11 limits step through each other, so a pairing comes back only after 209 days. */
export function dailyFor(date: string): Daily {
  const n = dayNumber(date)
  const topic = (n * 5) % TOPICS.length
  let limit = (n * 4 + 1) % LIMITS.length
  while (UNFAIR.has(`${topic}/${limit}`)) limit = (limit + 1) % LIMITS.length
  return build(date, topic, limit, String.fromCharCode(65 + ((n * 7) % 26)))
}
export function build(date: string, topic: number, limit: number, letter: string): Daily {
  const [title, theme, scene] = TOPICS[topic]
  return { date, title, theme, scene, limit: LIMITS[limit](letter) }
}

/** Breaking the day's limit keeps the score out of reach of B. */
export const CAP = 59
export function scoreDaily(o: Outfit, d: Daily): Score {
  const s = score(o, d.theme, [d.limit])
  return d.limit.ok(o) ? s : { ...s, total: Math.min(s.total, CAP), grade: gradeOf(Math.min(s.total, CAP)), tip: { kind: 'rule' } }
}

/** Days in a row up to today, or up to yesterday while today is still open. */
export function streak(done: Record<string, unknown>, today: string): number {
  let n = dayNumber(today), c = 0
  const key = (x: number) => new Date(x * 864e5).toISOString().slice(0, 10)
  if (!done[key(n)]) n--
  while (done[key(n)]) { c++; n-- }
  return c
}
export const dateLabel = (key: string, lang: Lang) => {
  const [, m, d] = key.split('-').map(Number)
  return lang === 'zh' ? `${m}月${d}日` : `${['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][m - 1]} ${d}`
}
