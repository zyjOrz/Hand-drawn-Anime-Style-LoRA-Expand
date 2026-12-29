import { text } from '../i18n'
import { loadImage } from './Compositor'

const W = 1080
const H = 1920

function cover(c: CanvasRenderingContext2D, img: HTMLImageElement) {
  const k = Math.max(W / img.naturalWidth, H / img.naturalHeight)
  const w = img.naturalWidth * k, h = img.naturalHeight * k
  c.drawImage(img, (W - w) / 2, (H - h) / 2, w, h)
}

/** Full-size portrait: scene, figure and a gold-leaf caption. */
export async function takePhoto(figure: HTMLCanvasElement, sceneSrc: string, caption: string): Promise<Blob> {
  const el = document.createElement('canvas')
  el.width = W
  el.height = H
  const c = el.getContext('2d')!
  cover(c, await loadImage(sceneSrc))
  const fh = 1640, fw = (figure.width / figure.height) * fh, fx = (W - fw) / 2, fy = 118
  const shadow = c.createRadialGradient(W / 2, 0, 0, W / 2, 0, 300)
  shadow.addColorStop(0, 'rgba(43,24,58,.42)')
  shadow.addColorStop(1, 'rgba(43,24,58,0)')
  c.save()
  c.translate(0, fy + fh - 34)
  c.scale(1, 0.13)
  c.fillStyle = shadow
  c.fillRect(0, -320, W, 640)
  c.restore()
  c.drawImage(figure, fx, fy, fw, fh)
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
  const t = text(), css = getComputedStyle(document.documentElement)
  const big = `${css.getPropertyValue('--display-w')} 66px ${css.getPropertyValue('--display')}`, small = "500 32px 'Noto Serif SC', serif"
  // The font is split into character ranges, so ask for exactly these glyphs.
  await Promise.all([document.fonts.load(big, caption), document.fonts.load(small, t.title)]).catch(() => {})
  c.textAlign = 'center'
  c.fillStyle = '#fff6e6'
  c.font = big
  c.fillText(caption, W / 2, H - 128, W - 160)
  c.fillStyle = 'rgba(247,226,186,.92)'
  c.font = small
  c.fillText(t.title, W / 2, H - 78)
  return new Promise((res, rej) => el.toBlob((b) => (b ? res(b) : rej(new Error(t.photoFailed))), 'image/png'))
}

export function lookThumb(figure: HTMLCanvasElement): string {
  const el = document.createElement('canvas')
  const h = 420
  el.height = h
  el.width = Math.round((figure.width / figure.height) * h)
  const c = el.getContext('2d')!
  c.imageSmoothingQuality = 'high'
  c.drawImage(figure, 0, 0, el.width, el.height)
  return el.toDataURL('image/webp', 0.86)
}
