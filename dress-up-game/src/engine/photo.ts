import { dateLabel, type Daily } from '../data/daily'
import { TAGS, type Score } from '../data/style'
import { text, type Lang } from '../i18n'
import { loadImage } from './Compositor'
import type { Rect } from './effects'

const W = 1080
const H = 1920

function cover(c: CanvasRenderingContext2D, img: HTMLImageElement) {
  const k = Math.max(W / img.naturalWidth, H / img.naturalHeight)
  const w = img.naturalWidth * k, h = img.naturalHeight * k
  c.drawImage(img, (W - w) / 2, (H - h) / 2, w, h)
}

const blobOf = (el: HTMLCanvasElement) => new Promise<Blob>((res, rej) => el.toBlob((b) => (b ? res(b) : rej(new Error(text().photoFailed))), 'image/png'))
const faces = () => {
  const css = getComputedStyle(document.documentElement)
  return { display: (px: number) => `${css.getPropertyValue('--display-w')} ${px}px ${css.getPropertyValue('--display')}`, plain: (px: number, w = 500) => `${w} ${px}px ${css.getPropertyValue('--text') || "'Noto Serif SC', serif"}` }
}

/** Paints the running effects on the picture, behind her and in front of her. */
export type Air = (c: CanvasRenderingContext2D, w: number, h: number, fig: Rect, behind: boolean) => void

/** The scene with her standing in it, inside a thin gold frame. */
async function backdrop(figure: HTMLCanvasElement, sceneSrc: string, fh: number, fy: number, air?: Air) {
  const el = document.createElement('canvas')
  el.width = W
  el.height = H
  const c = el.getContext('2d')!
  cover(c, await loadImage(sceneSrc))
  const fw = (figure.width / figure.height) * fh, fx = (W - fw) / 2
  const shadow = c.createRadialGradient(W / 2, 0, 0, W / 2, 0, 300)
  shadow.addColorStop(0, 'rgba(43,24,58,.42)')
  shadow.addColorStop(1, 'rgba(43,24,58,0)')
  c.save()
  c.translate(0, fy + fh - 34)
  c.scale(1, 0.13)
  c.fillStyle = shadow
  c.fillRect(0, -320, W, 640)
  c.restore()
  const at = { x: fx, y: fy, w: fw, h: fh }
  air?.(c, W, H, at, true)
  c.drawImage(figure, fx, fy, fw, fh)
  air?.(c, W, H, at, false)
  const veil = c.createLinearGradient(0, H - 330, 0, H)
  veil.addColorStop(0, 'rgba(48,28,66,0)')
  veil.addColorStop(1, 'rgba(48,28,66,.78)')
  c.fillStyle = veil
  c.fillRect(0, H - 330, W, 330)
  c.strokeStyle = 'rgba(244,220,170,.85)'
  c.lineWidth = 3
  c.strokeRect(34, 34, W - 68, H - 68)
  c.lineWidth = 1
  c.strokeRect(46, 46, W - 92, H - 92)
  return { el, c }
}

/** Full-size portrait: scene, figure and a gold-leaf caption. */
export async function takePhoto(figure: HTMLCanvasElement, sceneSrc: string, caption: string, air?: Air): Promise<Blob> {
  const { el, c } = await backdrop(figure, sceneSrc, 1640, 118, air)
  const t = text(), f = faces(), big = f.display(66), small = "500 32px 'Noto Serif SC', serif"
  // The font is split into character ranges, so ask for exactly these glyphs.
  await Promise.all([document.fonts.load(big, caption), document.fonts.load(small, t.title)]).catch(() => {})
  c.textAlign = 'center'
  c.fillStyle = '#fff6e6'
  c.font = big
  c.fillText(caption, W / 2, H - 128, W - 160)
  c.fillStyle = 'rgba(247,226,186,.92)'
  c.font = small
  c.fillText(t.title, W / 2, H - 78)
  return blobOf(el)
}

/** Chinese breaks anywhere, English between words. */
function wrap(c: CanvasRenderingContext2D, s: string, width: number, lang: Lang) {
  const lines: string[] = []
  let line = ''
  for (const bit of lang === 'zh' ? [...s] : s.split(/(?<= )/)) {
    if (line && c.measureText(line + bit).width > width && !/[，。？！、”）]/.test(bit)) { lines.push(line.trim()); line = '' }
    line += bit
  }
  lines.push(line.trim())
  // Never leave one or two characters alone on the last line.
  if (lang === 'zh' && lines.length === 2 && lines[1].length < 4) { const all = [...s], k = Math.ceil(all.length / 2); return [all.slice(0, k).join(''), all.slice(k).join('')] }
  // Two English lines read best when they are about the same length.
  if (lang === 'en' && lines.length === 2) {
    const words = s.split(' '), cut = (k: number) => [words.slice(0, k).join(' '), words.slice(k).join(' ')], widest = (k: number) => Math.max(...cut(k).map((l) => c.measureText(l).width))
    return cut(words.map((_, k) => k).slice(1).reduce((a, k) => (widest(k) < widest(a) ? k : a), 1))
  }
  return lines
}

/** The day's theme, her look and the stamp, ready to send to a friend. */
export async function dailyCard(figure: HTMLCanvasElement, sceneSrc: string, day: Daily, score: Score, lang: Lang, air?: Air): Promise<Blob> {
  const { el, c } = await backdrop(figure, sceneSrc, 1300, 366, air)
  const t = text(), f = faces()
  const head = `${t.daily} · ${dateLabel(day.date, lang)}`, title = day.title[lang], limit = `${t.cardLimit}${lang === 'zh' ? '：' : ': '}${day.limit.label[lang]}`
  const foot = `${t.title} · yuexiayifang.github.io`, tags = day.theme.map((x) => TAGS[x][lang]).join('  ·  '), points = `${score.total} ${t.points}`
  await Promise.all([
    document.fonts.load(f.display(70), title + t.title), document.fonts.load(f.plain(34, 600), head + limit + tags + points), document.fonts.load(f.plain(30), foot), document.fonts.load("600 170px 'Moonlit Cormorant'", 'SABC'),
  ]).catch(() => {})

  const top = c.createLinearGradient(0, 0, 0, 470)
  top.addColorStop(0, 'rgba(48,28,66,.88)')
  top.addColorStop(0.72, 'rgba(48,28,66,.7)')
  top.addColorStop(1, 'rgba(48,28,66,0)')
  c.fillStyle = top
  c.fillRect(48, 48, W - 96, 470)
  c.textAlign = 'center'
  c.textBaseline = 'alphabetic'
  c.fillStyle = 'rgba(247,226,186,.95)'
  c.font = f.plain(34, 600)
  c.fillText(head, W / 2, 142)
  c.fillStyle = '#fff6e6'
  c.font = f.display(70)
  const lines = wrap(c, title, W - 220, lang)
  lines.forEach((l, i) => c.fillText(l, W / 2, 238 + i * 86, W - 180))
  c.fillStyle = 'rgba(247,226,186,.95)'
  c.font = f.plain(34, 600)
  c.fillText(tags, W / 2, 238 + lines.length * 86 - 14)

  // the stamp
  const x = 872, y = 640
  c.save()
  c.translate(x, y)
  c.rotate(-0.12)
  c.shadowColor = 'rgba(30,14,44,.5)'
  c.shadowBlur = 34
  c.shadowOffsetY = 12
  const foil = c.createLinearGradient(-110, -110, 110, 110)
  for (const [k, col] of [[0, '#fbeecb'], [0.32, '#d9ae66'], [0.52, '#fff3d2'], [0.74, '#c2904a'], [1, '#f3d9a0']] as const) foil.addColorStop(k, col)
  c.fillStyle = foil
  c.beginPath()
  c.arc(0, 0, 124, 0, 7)
  c.fill()
  c.shadowColor = 'transparent'
  c.fillStyle = '#4b2c60'
  c.beginPath()
  c.arc(0, 0, 108, 0, 7)
  c.fill()
  c.strokeStyle = 'rgba(246,223,174,.7)'
  c.lineWidth = 2
  c.beginPath()
  c.arc(0, 0, 97, 0, 7)
  c.stroke()
  c.fillStyle = foil
  c.font = "600 170px 'Moonlit Cormorant'"
  c.textBaseline = 'middle'
  c.fillText(score.grade, 0, 8)
  c.restore()
  c.textBaseline = 'alphabetic'
  c.font = f.plain(50, 600)
  c.lineWidth = 10
  c.lineJoin = 'round'
  c.strokeStyle = 'rgba(48,28,66,.72)'
  c.strokeText(points, x, y + 200)
  c.fillStyle = '#fff6e6'
  c.fillText(points, x, y + 200)

  const low = c.createLinearGradient(0, H - 420, 0, H - 48)
  low.addColorStop(0, 'rgba(48,28,66,0)')
  low.addColorStop(0.5, 'rgba(48,28,66,.72)')
  low.addColorStop(1, 'rgba(48,28,66,.9)')
  c.fillStyle = low
  c.fillRect(48, H - 420, W - 96, 372)
  c.fillStyle = '#fff6e6'
  c.font = f.plain(38, 600)
  c.fillText(limit, W / 2, H - 172, W - 180)
  c.fillStyle = 'rgba(247,226,186,.92)'
  c.font = f.plain(30)
  c.fillText(foot, W / 2, H - 108)
  return blobOf(el)
}

export function lookThumb(figure: HTMLCanvasElement, h = 420): string {
  const el = document.createElement('canvas')
  el.height = h
  el.width = Math.round((figure.width / figure.height) * h)
  const c = el.getContext('2d')!
  c.imageSmoothingQuality = 'high'
  c.drawImage(figure, 0, 0, el.width, el.height)
  return el.toDataURL('image/webp', 0.86)
}
