import { Effects, type EffectId, type Rect } from './effects'

/** Ambient petals, swap sparkles and the effects the player has switched on. One canvas lies in front of her, one behind. */
interface Petal { x: number; y: number; s: number; r: number; vr: number; vx: number; vy: number; ph: number; k: number; a: number }
interface Spark { x: number; y: number; vx: number; vy: number; life: number; max: number; s: number; r: number; gold: boolean }

const rand = (a: number, b: number) => a + Math.random() * (b - a)

function sprite(size: number, paint: (c: CanvasRenderingContext2D, s: number) => void) {
  const el = document.createElement('canvas')
  el.width = el.height = size
  paint(el.getContext('2d')!, size)
  return el
}

const petalSprites = () =>
  [['#fff3f6', '#f3b6c9', '#dd86a4'], ['#fffafb', '#f8d3dd', '#e9a5ba'], ['#fff7fb', '#dcc4ee', '#b18fd4']].map(([hi, mid, lo]) =>
    sprite(96, (c, s) => {
      c.translate(s / 2, s / 2)
      const g = c.createRadialGradient(-8, -14, 2, 0, 0, 46)
      g.addColorStop(0, hi); g.addColorStop(0.55, mid); g.addColorStop(1, lo)
      c.fillStyle = g
      c.beginPath()
      c.moveTo(0, 40)
      c.bezierCurveTo(-34, 22, -34, -26, -9, -38)
      c.quadraticCurveTo(-3, -34, 1, -28)
      c.quadraticCurveTo(6, -35, 13, -37)
      c.bezierCurveTo(35, -20, 30, 24, 0, 40)
      c.fill()
      c.strokeStyle = 'rgba(255,255,255,.4)'
      c.lineWidth = 1.2
      for (const k of [-14, -5, 5, 14]) {
        c.beginPath(); c.moveTo(0, 36); c.quadraticCurveTo(k * 1.3, 4, k, -24); c.stroke()
      }
    }))

/** Snow for the winter street: two soft flakes and one crystal. */
const flakeSprites = () =>
  [0, 1, 2].map((kind) =>
    sprite(96, (c, s) => {
      const m = s / 2
      const g = c.createRadialGradient(m, m, 0, m, m, kind ? m * 0.62 : m * 0.42)
      g.addColorStop(0, 'rgba(255,255,255,.95)'); g.addColorStop(0.5, kind ? 'rgba(240,247,255,.5)' : 'rgba(240,247,255,.8)'); g.addColorStop(1, 'rgba(225,238,255,0)')
      if (kind < 2) { c.fillStyle = g; c.fillRect(0, 0, s, s); return }
      c.translate(m, m); c.strokeStyle = 'rgba(248,252,255,.95)'; c.lineWidth = 4; c.lineCap = 'round'
      for (let i = 0; i < 6; i++) {
        c.beginPath(); c.moveTo(0, 0); c.lineTo(0, -36); c.moveTo(0, -20); c.lineTo(-10, -30); c.moveTo(0, -20); c.lineTo(10, -30); c.stroke()
        c.rotate(Math.PI / 3)
      }
    }))

const glintSprite = (rgb: string) =>
  sprite(96, (c, s) => {
    const m = s / 2
    const halo = c.createRadialGradient(m, m, 0, m, m, m)
    halo.addColorStop(0, `rgba(255,255,255,1)`); halo.addColorStop(0.12, `rgba(${rgb},.85)`); halo.addColorStop(0.4, `rgba(${rgb},.16)`); halo.addColorStop(1, `rgba(${rgb},0)`)
    c.fillStyle = halo; c.fillRect(0, 0, s, s)
    c.globalCompositeOperation = 'lighter'
    for (const a of [0, Math.PI / 2]) {
      c.save(); c.translate(m, m); c.rotate(a); c.scale(1, 0.045)
      const ray = c.createRadialGradient(0, 0, 0, 0, 0, m)
      ray.addColorStop(0, 'rgba(255,255,255,1)'); ray.addColorStop(1, `rgba(${rgb},0)`)
      c.fillStyle = ray; c.beginPath(); c.arc(0, 0, m, 0, 7); c.fill(); c.restore()
    }
  })

export class Fx {
  private ctx: CanvasRenderingContext2D
  private petals: Petal[] = []
  private sparks: Spark[] = []
  private art = petalSprites()
  private flakes = flakeSprites()
  /** Snow falls instead of petals. */
  snow = false
  private glints = [glintSprite('255,226,168'), glintSprite('255,205,230')]
  private raf = 0
  private last = performance.now()
  private w = 1
  private h = 1
  private calm = matchMedia('(prefers-reduced-motion: reduce)').matches
  private effects = new Effects(this.calm)
  private back: CanvasRenderingContext2D
  private wiped = true

  constructor(private canvas: HTMLCanvasElement, private behind: HTMLCanvasElement, private figure: () => Rect) {
    this.ctx = canvas.getContext('2d')!
    this.back = behind.getContext('2d')!
    this.resize()
    if (!this.calm) for (let i = 0; i < 18; i++) this.petals.push(this.petal(true))
    this.raf = requestAnimationFrame(this.frame)
  }

  resize = () => {
    const dpr = Math.min(devicePixelRatio || 1, 2)
    this.w = this.canvas.clientWidth || 1
    this.h = this.canvas.clientHeight || 1
    for (const [el, c] of [[this.canvas, this.ctx], [this.behind, this.back]] as const) {
      el.width = Math.round(this.w * dpr)
      el.height = Math.round(this.h * dpr)
      c.setTransform(dpr, 0, 0, dpr, 0, 0)
    }
  }

  setEffects(ids: readonly EffectId[]) { this.effects.set(ids) }
  /** The same moment again on a photo: `fig` is where she stands there. */
  paint(c: CanvasRenderingContext2D, w: number, h: number, fig: Rect, behind: boolean) { this.effects.draw(c, w, h, Math.min(w / 390, h / 760), fig, behind) }

  private petal(anywhere = false): Petal {
    const near = Math.random() < 0.2
    return {
      x: rand(-0.1, 1.1) * this.w, y: anywhere ? rand(0, 1) * this.h : -30, s: near ? rand(20, 28) : rand(8, 16), r: rand(0, 6.3), vr: rand(-1.2, 1.2),
      vx: rand(6, 22), vy: near ? rand(42, 60) : rand(20, 38), ph: rand(0, 6.3), k: Math.floor(rand(0, 3)), a: near ? 0.62 : rand(0.6, 0.95),
    }
  }

  /** Sparkles along the light band, in overlay pixels. */
  band(cx: number, y: number, half: number) {
    if (this.calm) return
    for (let i = 0; i < 3; i++) this.spark(cx + rand(-half, half), y + rand(-10, 10), rand(-18, 18), rand(-34, 10))
  }

  burst(cx: number, cy: number, rx: number, ry: number, n = 26) {
    if (this.calm) return
    for (let i = 0; i < n; i++) {
      const a = rand(0, 6.283), d = Math.sqrt(Math.random())
      this.spark(cx + Math.cos(a) * rx * d, cy + Math.sin(a) * ry * d, Math.cos(a) * 26, Math.sin(a) * 18 - 14)
    }
    for (let i = 0; i < 7; i++) {
      const p = this.petal()
      Object.assign(p, { x: cx + rand(-rx, rx), y: cy + rand(-ry, ry * 0.3), vy: rand(30, 60), vx: rand(-40, 40), s: rand(9, 17) })
      this.petals.push(p)
    }
  }

  private spark(x: number, y: number, vx: number, vy: number) {
    const max = rand(0.5, 1.25)
    this.sparks.push({ x, y, vx, vy, life: 0, max, s: Math.random() < 0.22 ? rand(30, 46) : rand(9, 22), r: rand(-0.3, 0.3), gold: Math.random() < 0.68 })
  }

  private frame = (now: number) => {
    const dt = Math.min((now - this.last) / 1000, 0.05)
    this.last = now
    const { ctx } = this
    ctx.clearRect(0, 0, this.w, this.h)
    this.petals = this.petals.filter((p) => p.y < this.h + 40)
    const { effects } = this
    effects.step(dt)
    // The chosen effects have the air to themselves; only snow keeps falling with them.
    if (!this.calm && (effects.idle || this.snow)) while (this.petals.length < 18) this.petals.push(this.petal())
    for (const p of this.petals) {
      p.ph += dt * 1.5; p.r += p.vr * dt
      p.x += (p.vx + Math.sin(p.ph) * 20) * dt; p.y += p.vy * dt
      if (p.x > this.w + 40) p.x = -30
      ctx.save()
      ctx.translate(p.x, p.y); ctx.rotate(p.r)
      if (!this.snow) ctx.scale(1, 0.35 + 0.65 * Math.abs(Math.cos(p.ph * 0.9)))
      ctx.globalAlpha = p.a
      ctx.drawImage(this.snow ? this.flakes[p.k === 2 && p.s < 18 ? 0 : p.k] : this.art[p.k], -p.s / 2, -p.s / 2, p.s, p.s)
      ctx.restore()
    }
    if (!effects.idle || !this.wiped) {
      const { back } = this
      back.clearRect(0, 0, this.w, this.h)
      this.wiped = effects.idle
      const fig = effects.circling ? this.figure() : { x: 0, y: 0, w: 0, h: 0 }, u = Math.min(this.w / 390, this.h / 760)
      effects.draw(back, this.w, this.h, u, fig, true)
      effects.draw(ctx, this.w, this.h, u, fig, false)
    }
    ctx.globalCompositeOperation = 'lighter'
    this.sparks = this.sparks.filter((s) => (s.life += dt) < s.max)
    for (const s of this.sparks) {
      const t = s.life / s.max
      s.x += s.vx * dt; s.y += s.vy * dt; s.vy += 26 * dt
      const k = Math.sin(Math.PI * Math.min(t * 1.15, 1)) * s.s
      ctx.save(); ctx.translate(s.x, s.y); ctx.rotate(s.r); ctx.globalAlpha = 1 - t * 0.5
      ctx.drawImage(this.glints[s.gold ? 0 : 1], -k / 2, -k / 2, k, k)
      ctx.restore()
    }
    ctx.globalCompositeOperation = 'source-over'
    this.raf = requestAnimationFrame(this.frame)
  }

  destroy() { cancelAnimationFrame(this.raf) }
}
