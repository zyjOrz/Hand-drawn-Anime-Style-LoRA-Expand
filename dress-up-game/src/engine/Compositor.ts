import { text } from '../i18n'
import type { LayerDef } from './types'

const SWEEP_MS = 760
const SOFT = 0.16
const BOING_MS = 1900

interface Sweep {
  start: number
  top: number
  bottom: number
}
interface Node {
  def: LayerDef
  img: HTMLImageElement
  state: 'in' | 'out' | 'idle'
  sweep?: Sweep
}

/** The same picture in another place is another layer: a hair clip moves when the hairstyle changes. */
const key = (d: LayerDef) => `${d.src}@${d.x},${d.y}`

const cache = new Map<string, Promise<HTMLImageElement>>()
export function loadImage(src: string): Promise<HTMLImageElement> {
  let p = cache.get(src)
  if (!p) {
    p = new Promise((resolve, reject) => {
      const img = new Image()
      img.decoding = 'async'
      img.onload = () => resolve(img)
      img.onerror = () => {
        cache.delete(src)
        reject(new Error(text().loadFailed))
      }
      img.src = src
    })
    cache.set(src, p)
  }
  return p
}

const ease = (t: number) => (t < 0.5 ? 2 * t * t : 1 - (-2 * t + 2) ** 2 / 2)

/** Draws the dressed figure. Swaps are a single light band: new clothes above it, old clothes below it. */
export class Compositor {
  private nodes: Node[] = []
  private ctx: CanvasRenderingContext2D
  private tmp = document.createElement('canvas')
  private raf = 0
  private ticket = 0
  private boing = -1e9
  private nap = 0
  private calm = matchMedia('(prefers-reduced-motion: reduce)').matches
  onSweep?: (yFraction: number, top: number, bottom: number) => void

  constructor(
    private canvas: HTMLCanvasElement,
    readonly width: number,
    readonly height: number,
  ) {
    canvas.width = width
    canvas.height = height
    this.ctx = canvas.getContext('2d')!
    // Phones may drop the picture while the game is in the background; paint it again on the way back.
    canvas.addEventListener('contextrestored', this.repaint)
    document.addEventListener('visibilitychange', this.repaint)
  }

  private repaint = () => { if (!document.hidden) this.draw(performance.now()) }

  async setLayers(defs: LayerDef[], animate: boolean) {
    const ticket = ++this.ticket
    const hidden = new Set(defs.flatMap((d) => d.hides ?? []))
    const visible = defs.filter((d) => !d.tag?.split(' ').some((t) => hidden.has(t)))
    const imgs = await Promise.all(visible.map((d) => loadImage(d.src)))
    if (ticket !== this.ticket) return

    const live = this.nodes.filter((n) => n.state !== 'out')
    const next = new Map(visible.map((d, i) => [key(d), { def: d, img: imgs[i] }]))
    const have = new Set(live.map((n) => key(n.def)))
    const leaving = live.filter((n) => !next.has(key(n.def)))
    const entering = [...next.values()].filter((n) => !have.has(key(n.def)))
    if (!leaving.length && !entering.length) return

    if (!animate || document.hidden) {
      this.nodes = [...next.values()].map((n) => ({ ...n, state: 'idle' as const }))
      this.sort()
      this.draw(performance.now())
      this.hop(400)
      return
    }
    // The body underneath never sweeps, only what is worn.
    const moving = [...leaving.map((n) => n.def), ...entering.map((n) => n.def)]
    const sweep: Sweep = {
      start: performance.now(),
      top: Math.min(...moving.map((d) => d.y)),
      bottom: Math.max(...moving.map((d) => d.y + d.h)),
    }
    for (const n of leaving) Object.assign(n, { state: 'out', sweep })
    this.nodes = this.nodes.filter((n) => n.state !== 'out' || n.sweep === sweep)
    for (const n of entering) this.nodes.push({ ...n, state: 'in', sweep })
    this.sort()
    this.start()
    this.hop(SWEEP_MS)
  }

  /** Springy hair clips give a little jump once they are on, and again every few seconds. */
  private hop(wait: number) {
    clearTimeout(this.nap)
    if (this.calm || !this.nodes.some((n) => n.def.bounce)) return
    this.nap = window.setTimeout(() => {
      if (!document.hidden) {
        this.boing = performance.now()
        this.start()
      }
      this.hop(BOING_MS + 3200)
    }, wait)
  }

  private sort() {
    this.nodes.sort((a, b) => a.def.z - b.def.z)
  }

  private start() {
    if (!this.raf) this.raf = requestAnimationFrame(this.frame)
  }

  private frame = (now: number) => {
    this.raf = 0
    for (const n of this.nodes) if (n.state === 'in' && now - n.sweep!.start >= SWEEP_MS) n.state = 'idle'
    this.nodes = this.nodes.filter((n) => n.state !== 'out' || now - n.sweep!.start < SWEEP_MS)
    this.draw(now)
    const active = this.nodes.find((n) => n.state !== 'idle')
    if (active) {
      const s = active.sweep!
      const t = ease(Math.min((now - s.start) / SWEEP_MS, 1))
      this.onSweep?.((s.top + (s.bottom - s.top) * t) / this.height, s.top / this.height, s.bottom / this.height)
      this.start()
    } else if (now - this.boing < BOING_MS) this.start()
  }

  private draw(now: number) {
    const { ctx } = this
    ctx.clearRect(0, 0, this.width, this.height)
    for (const n of this.nodes) {
      const t = (now - this.boing) / 1000
      if (n.state !== 'idle') this.drawSwept(n, now)
      else if (n.def.bounce && t >= 0 && t * 1000 < BOING_MS) this.drawSprung(n, t)
      else ctx.drawImage(n.img, n.def.x, n.def.y, n.def.w, n.def.h)
    }
  }

  /** Squash, stretch and sway around the foot of the coil, dying away. */
  private drawSprung({ img, def }: Node, t: number) {
    const { ctx } = this
    const [px, py] = def.bounce!
    const lean = def.x < this.width / 2 ? -1 : 1
    const fade = Math.exp(-2.6 * t) * Math.min(1, (BOING_MS / 1000 - t) * 5)
    ctx.save()
    ctx.translate(def.x + def.w * px, def.y + def.h * py)
    ctx.rotate(lean * 0.2 * fade * Math.sin(t * 15))
    ctx.scale(1 + 0.05 * fade * Math.sin(t * 21), 1 - 0.24 * fade * Math.sin(t * 21))
    ctx.drawImage(img, -def.w * px, -def.h * py, def.w, def.h)
    ctx.restore()
  }

  private drawSwept(n: Node, now: number) {
    const { def, sweep } = n
    const s = sweep!
    const span = Math.max(s.bottom - s.top, 1)
    const soft = span * SOFT
    const line = s.top - soft + (span + soft * 2) * ease(Math.min(Math.max((now - s.start) / SWEEP_MS, 0), 1))
    const t = this.tmp
    if (t.width < def.w || t.height < def.h) {
      t.width = Math.max(t.width, def.w)
      t.height = Math.max(t.height, def.h)
    }
    const c = t.getContext('2d')!
    c.globalCompositeOperation = 'copy'
    c.drawImage(n.img, 0, 0, def.w, def.h)
    if (n.state === 'in') {
      // Freshly revealed cloth glows for a moment behind the band.
      const glow = c.createLinearGradient(0, line - soft * 1.9 - def.y, 0, line + soft - def.y)
      glow.addColorStop(0, 'rgba(255,246,226,0)')
      glow.addColorStop(0.72, 'rgba(255,240,214,.78)')
      glow.addColorStop(1, 'rgba(255,255,255,.95)')
      c.globalCompositeOperation = 'source-atop'
      c.fillStyle = glow
      c.fillRect(0, line - soft * 1.9 - def.y, def.w, soft * 2.9)
    }
    const g = c.createLinearGradient(0, line - soft - def.y, 0, line + soft - def.y)
    const [a, b] = n.state === 'in' ? [1, 0] : [0, 1]
    g.addColorStop(0, `rgba(0,0,0,${a})`)
    g.addColorStop(1, `rgba(0,0,0,${b})`)
    c.globalCompositeOperation = 'destination-in'
    c.fillStyle = g
    c.fillRect(0, 0, t.width, t.height)
    this.ctx.drawImage(t, 0, 0, def.w, def.h, def.x, def.y, def.w, def.h)
  }

  /** Finish any running swap so exports never catch a half-dressed frame. */
  settle() {
    this.nodes = this.nodes.filter((n) => n.state !== 'out')
    for (const n of this.nodes) n.state = 'idle'
    this.boing = -1e9
    this.draw(performance.now())
    return this.canvas
  }

  destroy() {
    cancelAnimationFrame(this.raf)
    clearTimeout(this.nap)
    this.ticket++
    this.canvas.removeEventListener('contextrestored', this.repaint)
    document.removeEventListener('visibilitychange', this.repaint)
  }
}
