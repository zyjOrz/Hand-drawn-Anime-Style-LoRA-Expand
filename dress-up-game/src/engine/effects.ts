/** Six ambient effects the player can switch on and off, drawn with a handful of cached sprites. */
export type EffectId = 'bubbles' | 'roses' | 'feathers' | 'foxfire' | 'orbit' | 'crystals'
export const EFFECT_IDS: EffectId[] = ['bubbles', 'roses', 'feathers', 'foxfire', 'orbit', 'crystals']

/** Where the figure stands on the canvas that is being painted. */
export interface Rect { x: number; y: number; w: number; h: number }
/** Positions are fractions of the picture, so a photo can be painted from the very same moment. */
interface Mote { x: number; y: number; vx: number; vy: number; s: number; r: number; vr: number; ph: number; sp: number; k: number; a: number; age: number }

const TAU = Math.PI * 2
const rand = (a: number, b: number) => a + Math.random() * (b - a)

function sprite(size: number, paint: (c: CanvasRenderingContext2D, s: number) => void) {
  const el = document.createElement('canvas')
  el.width = el.height = size
  paint(el.getContext('2d')!, size)
  return el
}
type Art = HTMLCanvasElement[]

const bubbleArt = (): Art => [0, 1].map((kind) => sprite(160, (c, s) => {
  const m = s / 2, r = m - 6
  const body = c.createRadialGradient(m, m, r * 0.5, m, m, r)
  body.addColorStop(0, 'rgba(255,255,255,0)'); body.addColorStop(0.72, 'rgba(226,240,255,.07)'); body.addColorStop(0.94, 'rgba(240,226,255,.34)'); body.addColorStop(1, 'rgba(255,255,255,.62)')
  c.fillStyle = body
  c.beginPath(); c.arc(m, m, r, 0, TAU); c.fill()
  c.save(); c.clip(); c.filter = 'blur(3px)'; c.lineCap = 'round'
  const film = kind ? ['255,170,214', '150,226,255', '255,232,160'] : ['150,214,255', '216,176,255', '170,255,226']
  film.forEach((rgb, i) => {
    c.strokeStyle = `rgba(${rgb},.62)`; c.lineWidth = 7 - i
    c.beginPath(); c.arc(m, m, r - 5 - i * 5, (kind ? 0.2 : 0.7) + i * 0.5, (kind ? 1.5 : 2.2) + i * 0.62); c.stroke()
    c.beginPath(); c.arc(m, m, r - 5 - i * 4, 3.5 + i * 0.4, 4.4 + i * 0.4); c.stroke()
  })
  c.restore()
  c.strokeStyle = 'rgba(255,255,255,.75)'; c.lineWidth = 1.6
  c.beginPath(); c.arc(m, m, r, 0, TAU); c.stroke()
  c.filter = 'blur(1.2px)'; c.fillStyle = 'rgba(255,255,255,.95)'
  c.save(); c.translate(m - r * 0.42, m - r * 0.5); c.rotate(-0.72); c.beginPath(); c.ellipse(0, 0, 15, 7, 0, 0, TAU); c.fill(); c.restore()
  c.beginPath(); c.arc(m - r * 0.66, m - r * 0.18, 3.6, 0, TAU); c.fill()
  c.fillStyle = 'rgba(255,255,255,.55)'
  c.save(); c.translate(m + r * 0.46, m + r * 0.54); c.rotate(-0.8); c.beginPath(); c.ellipse(0, 0, 9, 3.4, 0, 0, TAU); c.fill(); c.restore()
}))

/** Three cream petals, cupped, each with one side of its lip rolled over. */
const roseArt = (): Art => [['#ffffff', '#f7efe6', '#cdb7a8', 1], ['#ffffff', '#f3edf4', '#bfb2c8', -1], ['#fffef8', '#f6efdc', '#cbb892', 1]].map(([hi, mid, lo, flip], k) => sprite(144, (c, s) => {
  c.translate(s / 2, s / 2); c.scale((flip as number) * [1, 0.86, 1.06][k], [1, 1.04, 0.86][k])
  const edge = () => {
    c.beginPath(); c.moveTo(4, 56)
    c.bezierCurveTo(-20, 52, -50, 22, -54, -8); c.bezierCurveTo(-57, -36, -34, -54, -8, -52)
    c.bezierCurveTo(16, -58, 46, -46, 53, -16); c.bezierCurveTo(58, 14, 30, 50, 4, 56); c.closePath()
  }
  const cup = c.createRadialGradient(8, 4, 3, -2, -4, 66)
  cup.addColorStop(0, lo as string); cup.addColorStop(0.36, mid as string); cup.addColorStop(0.74, hi as string); cup.addColorStop(1, mid as string)
  edge(); c.fillStyle = cup; c.fill()
  c.save(); edge(); c.clip()
  c.filter = 'blur(7px)'
  c.fillStyle = 'rgba(150,118,128,.42)'  // the shade under the rolled lip and down in the cup
  c.beginPath(); c.moveTo(-60, 6); c.bezierCurveTo(-40, -30, -10, -36, 24, -30); c.bezierCurveTo(0, -20, -24, -8, -34, 26); c.closePath(); c.fill()
  c.beginPath(); c.moveTo(4, 60); c.bezierCurveTo(-6, 34, 0, 16, 10, 4); c.bezierCurveTo(18, 20, 20, 40, 4, 60); c.fill()
  c.filter = 'blur(2.4px)'
  const lip = c.createLinearGradient(-40, -52, -14, -18)
  lip.addColorStop(0, '#ffffff'); lip.addColorStop(0.6, hi as string); lip.addColorStop(1, mid as string)
  c.fillStyle = lip
  c.beginPath(); c.moveTo(-58, 12); c.bezierCurveTo(-64, -40, -30, -64, 34, -52); c.bezierCurveTo(12, -40, -26, -36, -40, -8); c.bezierCurveTo(-45, 4, -50, 12, -58, 12); c.fill()
  c.strokeStyle = 'rgba(255,255,255,.9)'; c.lineWidth = 5
  c.beginPath(); c.moveTo(50, -20); c.bezierCurveTo(54, 10, 32, 42, 8, 53); c.stroke()
  c.restore()
}))

const featherArt = (): Art => [0, 1].map((k) => sprite(160, (c, s) => {
  c.translate(s / 2, s / 2); c.rotate(-0.5)
  const bend = k ? 16 : -12
  const spine = (t: number): [number, number] => [bend * Math.sin(t * Math.PI) * 0.9, 66 - 136 * t]
  let seed = 7 + k * 13
  const noise = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647 }
  c.lineCap = 'round'
  for (const side of [-1, 1]) {
    let split = 0
    for (let i = 0; i < 150; i++) {
      const t = 0.1 + 0.89 * (i / 149)
      if (noise() < 0.035) split = 3 + noise() * 3
      split = Math.max(0, split - 0.8)
      const [x, y] = spine(t)
      const len = (side < 0 ? 26 : 32) * Math.sin(Math.PI * Math.min(1, t * 1.02) ** 0.72) ** 0.8 * (0.94 + noise() * 0.1) - split
      if (len <= 0.5) continue
      const sheen = Math.max(0, Math.sin(t * 5.2 + side))
      c.strokeStyle = `rgba(${22 + sheen * 40},${18 + sheen * 38},${34 + sheen * 78},.92)`
      c.lineWidth = 1.5
      c.beginPath(); c.moveTo(x, y); c.quadraticCurveTo(x + side * len * 0.62, y - len * 0.24, x + side * len, y - len * 0.82); c.stroke()
    }
    for (let i = 0; i < 9; i++) {  // down at the foot
      const [x, y] = spine(0.05 + i * 0.012)
      c.strokeStyle = 'rgba(60,54,84,.55)'; c.lineWidth = 0.9
      c.beginPath(); c.moveTo(x, y); c.bezierCurveTo(x + side * 8, y + 5 - i, x + side * 15, y - 2 - i, x + side * (12 + i), y - 9 - i * 1.5); c.stroke()
    }
  }
  c.strokeStyle = 'rgba(150,140,184,.95)'; c.lineWidth = 1.8
  c.beginPath(); c.moveTo(...spine(-0.07)); for (let i = 0; i <= 20; i++) c.lineTo(...spine(i / 20 * 0.97)); c.stroke()
}))

const FLAMES = 10
const flameArt = (): Art => Array.from({ length: FLAMES }, (_, f) => sprite(144, (c, s) => {
  const p = (f / FLAMES) * TAU, m = s / 2
  const glow = c.createRadialGradient(m, m + 14, 0, m, m + 14, m - 4)
  glow.addColorStop(0, 'rgba(120,196,255,.55)'); glow.addColorStop(0.4, 'rgba(64,120,255,.22)'); glow.addColorStop(1, 'rgba(50,80,255,0)')
  c.fillStyle = glow; c.fillRect(0, 0, s, s)
  c.globalCompositeOperation = 'lighter'
  const tongue = (w: number, h: number, sway: number, fill: string, blur: number) => {
    c.filter = `blur(${blur}px)`; c.fillStyle = fill
    const by = m + 36, tx = m + sway, ty = by - h
    c.beginPath(); c.moveTo(tx, ty)
    c.bezierCurveTo(m + w * 0.4 + sway * 0.4, by - h * 0.62, m + w * 1.1, by - h * 0.36, m + w * 0.8, by - w * 0.4)
    c.bezierCurveTo(m + w * 0.6, by + w * 0.34, m - w * 0.6, by + w * 0.34, m - w * 0.8, by - w * 0.4)
    c.bezierCurveTo(m - w * 1.1, by - h * 0.36, m - w * 0.2 + sway * 0.4, by - h * 0.56, tx, ty); c.fill()
  }
  tongue(22, 84 + 7 * Math.sin(p), 9 * Math.sin(p + 0.6), 'rgba(40,92,255,.72)', 4)
  tongue(11, 56 + 8 * Math.sin(p + 2), -13 + 7 * Math.cos(p), 'rgba(58,130,255,.6)', 3)
  tongue(15, 62 + 6 * Math.sin(p + 1.1), 6 * Math.sin(p + 1.3), 'rgba(70,170,255,.8)', 2.6)
  tongue(8.5, 38 + 5 * Math.sin(p + 2.4), 3 * Math.sin(p + 2), 'rgba(206,242,255,.95)', 2)
}))

const GOLD = ['#fffbe6', '#ffe6a3', '#e7b65a', '#a8712a'] as const
function star(c: CanvasRenderingContext2D, r: number) {
  c.beginPath()
  for (let i = 0; i < 10; i++) { const a = (i / 10) * TAU - Math.PI / 2, d = i % 2 ? r * 0.46 : r; c.lineTo(Math.cos(a) * d, Math.sin(a) * d) }
  c.closePath()
}
const orbitArt = (): Art => [0, 1, 2].map((k) => sprite(96, (c, s) => {
  c.translate(s / 2, s / 2)
  const halo = c.createRadialGradient(0, 0, 0, 0, 0, s / 2)
  halo.addColorStop(0, 'rgba(255,232,170,.6)'); halo.addColorStop(0.5, 'rgba(255,214,130,.16)'); halo.addColorStop(1, 'rgba(255,214,130,0)')
  c.fillStyle = halo; c.fillRect(-s / 2, -s / 2, s, s)
  const g = c.createLinearGradient(-18, -22, 18, 24)
  GOLD.forEach((col, i) => g.addColorStop(i / 3, col))
  c.fillStyle = g; c.strokeStyle = 'rgba(122,74,24,.75)'; c.lineWidth = 1.4; c.lineJoin = 'round'
  if (k === 0) { star(c, 25); c.lineWidth = 6; c.strokeStyle = g; c.stroke(); c.fill(); star(c, 11); c.fillStyle = 'rgba(255,255,255,.55)'; c.fill() }
  else if (k === 1) {
    c.rotate(-0.35)
    c.beginPath(); c.arc(0, 0, 25, 0.72, TAU - 0.72); c.bezierCurveTo(2, -15, 2, 15, Math.cos(0.72) * 25, Math.sin(0.72) * 25); c.closePath(); c.fill(); c.stroke()
    c.strokeStyle = 'rgba(255,255,255,.75)'; c.lineWidth = 2; c.beginPath(); c.arc(0, 0, 21, 2.2, 4); c.stroke()
  } else {
    const o = c.createRadialGradient(-4, -5, 1, 0, 0, 12)
    o.addColorStop(0, '#fff'); o.addColorStop(0.5, '#dfeaff'); o.addColorStop(1, '#93aee0')
    c.fillStyle = o; c.beginPath(); c.arc(0, 0, 11, 0, TAU); c.fill()
  }
}))

const iceArt = (): Art => [0, 1, 2, 3].map((k) => sprite(128, (c, s) => {
  const m = s / 2
  c.translate(m, m)
  const halo = c.createRadialGradient(0, 0, 0, 0, 0, m)
  halo.addColorStop(0, 'rgba(214,240,255,.36)'); halo.addColorStop(1, 'rgba(190,226,255,0)')
  c.fillStyle = halo; c.fillRect(-m, -m, s, s)
  c.lineCap = c.lineJoin = 'round'
  if (k < 2) {  // two different snow crystals
    for (const [w, col] of [[6.4, 'rgba(112,170,226,.5)'], [3, 'rgba(250,254,255,.98)']] as const) {
      c.strokeStyle = col; c.lineWidth = w
      for (let i = 0; i < 6; i++) {
        c.save(); c.rotate((i / 6) * TAU); c.beginPath(); c.moveTo(0, 0); c.lineTo(0, -52)
        for (const [y, l] of k ? [[-18, 10], [-30, 15], [-42, 9]] : [[-26, 19], [-40, 11]]) { c.moveTo(-l, y - l * 0.7); c.lineTo(0, y); c.lineTo(l, y - l * 0.7) }
        c.stroke(); c.restore()
      }
      c.beginPath(); for (let i = 0; i <= 6; i++) c.lineTo(Math.sin((i / 6) * TAU) * (k ? 11 : 15), -Math.cos((i / 6) * TAU) * (k ? 11 : 15)); c.stroke()
    }
    c.fillStyle = 'rgba(214,240,255,.7)'; c.fill()
    return
  }
  // cut splinters of ice: a long one and a short one
  const h = k === 2 ? 48 : 34, w = k === 2 ? 15 : 19
  const facet = (pts: [number, number][], col: string) => { c.fillStyle = col; c.beginPath(); pts.forEach((p) => c.lineTo(...p)); c.closePath(); c.fill() }
  const top: [number, number] = [0, -h], low: [number, number] = [0, h], l1: [number, number] = [-w, -h * 0.36], l2: [number, number] = [-w, h * 0.3], r1: [number, number] = [w, -h * 0.36], r2: [number, number] = [w, h * 0.3], a1: [number, number] = [-w * 0.25, -h * 0.26], a2: [number, number] = [-w * 0.25, h * 0.38]
  facet([top, a1, a2, low, l2, l1], 'rgba(240,250,255,.86)'); facet([top, r1, r2, low, a2, a1], 'rgba(160,206,244,.78)')
  facet([top, r1, a1], 'rgba(222,242,255,.9)'); facet([low, r2, a2], 'rgba(116,170,226,.8)'); facet([top, l1, a1], 'rgba(255,255,255,.95)')
  c.strokeStyle = 'rgba(255,255,255,.9)'; c.lineWidth = 1.4
  c.beginPath(); [top, r1, r2, low, l2, l1, top].forEach((p) => c.lineTo(...p)); c.moveTo(...top); c.lineTo(...a1); c.lineTo(...a2); c.lineTo(...low); c.stroke()
}))

const twinkleArt = (): Art => [sprite(64, (c, s) => {
  const m = s / 2
  for (const a of [0, Math.PI / 2]) {
    c.save(); c.translate(m, m); c.rotate(a); c.scale(1, 0.07)
    const ray = c.createRadialGradient(0, 0, 0, 0, 0, m)
    ray.addColorStop(0, 'rgba(255,255,255,1)'); ray.addColorStop(1, 'rgba(200,232,255,0)')
    c.fillStyle = ray; c.beginPath(); c.arc(0, 0, m, 0, TAU); c.fill(); c.restore()
  }
})]

const PAINTERS: Record<EffectId, () => Art> = { bubbles: bubbleArt, roses: roseArt, feathers: featherArt, foxfire: flameArt, orbit: orbitArt, crystals: iceArt }
const COUNT: Record<EffectId, number> = { bubbles: 15, roses: 18, feathers: 11, foxfire: 7, orbit: 14, crystals: 20 }
const ready = new Map<EffectId, Art>()
const artOf = (id: EffectId) => { let a = ready.get(id); if (!a) ready.set(id, (a = PAINTERS[id]())); return a }
let twinkle: Art | undefined

/** Something new that enters the picture, or fills it at once when an effect is switched on. */
function mote(id: EffectId, anywhere: boolean, i: number): Mote {
  const near = Math.random() < 0.22
  const m: Mote = { x: rand(-0.04, 1.04), y: anywhere ? rand(-0.04, 1) : -0.06, vx: 0, vy: 0, s: 10, r: rand(0, TAU), vr: 0, ph: rand(0, TAU), sp: rand(0.8, 1.3), k: Math.floor(rand(0, 60)), a: 1, age: 0 }
  if (id === 'bubbles') return { ...m, y: anywhere ? rand(0.1, 1) : 1.08, vy: -rand(0.022, 0.05), s: near ? rand(40, 62) : rand(13, 32), r: rand(-0.4, 0.4), vr: rand(-0.12, 0.12), a: near ? 0.8 : 0.95 }
  if (id === 'roses') return { ...m, vx: rand(0.008, 0.03), vy: near ? rand(0.052, 0.07) : rand(0.028, 0.046), s: near ? rand(28, 38) : rand(13, 23), vr: rand(-0.9, 0.9), a: near ? 0.85 : 0.96 }
  if (id === 'feathers') return { ...m, vx: rand(-0.008, 0.012), vy: rand(0.022, 0.04), s: near ? rand(58, 76) : rand(30, 48), vr: rand(-0.3, 0.3), a: near ? 0.82 : 0.95 }
  if (id === 'crystals') return { ...m, vx: rand(-0.006, 0.012), vy: near ? rand(0.04, 0.056) : rand(0.02, 0.036), s: near ? rand(28, 40) : rand(11, 23), vr: rand(-0.7, 0.7), a: near ? 0.85 : 0.95 }
  // these two keep circling her; their place in the ring is given by their number
  return { ...m, x: i / COUNT[id], y: rand(0, 1), s: id === 'orbit' ? [25, 15, 11, 19, 12][i % 5] : rand(40, 56), k: id === 'orbit' ? [1, 0, 2, 0, 2, 0, 0][i % 7] : i }
}

export class Effects {
  private motes = new Map<EffectId, Mote[]>()
  private fade = new Map<EffectId, number>()
  private on = new Set<EffectId>()
  private clock = 0

  constructor(private still: boolean) {}

  set(ids: readonly EffectId[]) {
    const next = new Set(ids)
    for (const id of next) if (!this.motes.has(id)) {
      this.motes.set(id, Array.from({ length: COUNT[id] }, (_, i) => mote(id, true, i)))
      this.fade.set(id, this.still ? 1 : 0)
    }
    this.on = next
    if (this.still) for (const id of [...this.motes.keys()]) if (!next.has(id)) this.motes.delete(id)
  }
  /** Nothing to paint, not even something on its way out. */
  get idle() { return this.motes.size === 0 }
  get circling() { return this.motes.has('orbit') || this.motes.has('foxfire') }

  step(dt: number) {
    if (this.still || !(dt > 0)) return  // the first frame can be stamped before the clock was read
    this.clock += dt
    for (const [id, list] of this.motes) {
      const f = Math.min(1, Math.max(0, this.fade.get(id)! + (this.on.has(id) ? dt * 1.6 : -dt * 2)))
      this.fade.set(id, f)
      if (!f && !this.on.has(id)) { this.motes.delete(id); continue }
      list.forEach((p, i) => {
        p.age += dt; p.ph += dt * p.sp; p.r += p.vr * dt
        if (id === 'foxfire' || id === 'orbit') return
        const sway = { bubbles: 0.012, roses: 0.03, feathers: 0.05, crystals: 0.012 }[id]
        p.x += (p.vx + Math.sin(p.ph * (id === 'feathers' ? 0.9 : 1.3)) * sway) * dt
        p.y += p.vy * dt * (id === 'feathers' ? 0.72 + 0.5 * Math.abs(Math.cos(p.ph * 0.9)) : 1)
        if (p.x > 1.08) p.x = -0.07
        else if (p.x < -0.08) p.x = 1.07
        if (id === 'bubbles' ? p.y < -0.08 : p.y > 1.06) list[i] = mote(id, false, i)
      })
    }
  }

  /** Paints what is behind her or in front of her. `u` is the size of one phone pixel on this canvas. */
  draw(c: CanvasRenderingContext2D, w: number, h: number, u: number, fig: Rect, behind: boolean) {
    for (const [id, list] of this.motes) {
      const show = this.fade.get(id)!, art = artOf(id)
      c.save()
      if (id === 'orbit') this.ring(c, list, art, u, fig, behind, show)
      else if (id === 'foxfire') this.fires(c, list, art, u, fig, behind, show)
      else for (const p of list) {
        if ((p.k % 3 === 0) !== behind) continue  // a third of them drift past behind her
        const s = p.s * u * (behind ? 0.8 : 1)
        c.save()
        c.translate(p.x * w, p.y * h)
        c.globalAlpha = p.a * show
        if (id === 'bubbles') { c.rotate(p.r); const q = 1 + 0.05 * Math.sin(p.ph * 2.6); c.scale(q, 2 - q) }
        else if (id === 'feathers') { c.rotate(p.r * 0.4 + Math.sin(p.ph * 0.9) * 0.85); c.scale(1, 0.62 + 0.38 * Math.abs(Math.cos(p.ph * 0.55))) }
        else { c.rotate(p.r); c.scale(1, (id === 'roses' ? 0.32 : 0.5) + (id === 'roses' ? 0.68 : 0.5) * Math.abs(Math.cos(p.ph * 0.85))) }
        c.drawImage(art[p.k % art.length], -s / 2, -s / 2, s, s)
        c.restore()
        const spark = id === 'crystals' ? Math.max(0, Math.sin(p.ph * 1.9)) ** 8 : 0
        if (spark > 0.05) { twinkle ??= twinkleArt(); c.globalAlpha = spark * show; const t = s * 1.5; c.drawImage(twinkle[0], p.x * w - t / 2, p.y * h - t * 0.7, t, t) }
      }
      c.restore()
    }
  }

  /** Stars and crescents on two thin golden rings that lean around her. */
  private ring(c: CanvasRenderingContext2D, list: Mote[], art: Art, u: number, fig: Rect, behind: boolean, show: number) {
    const cx = fig.x + fig.w * 0.505, t = this.clock
    for (const [lane, rx, ry, cy, lean, speed] of [[0, 0.43, 0.085, 0.46, -0.2, 0.42], [1, 0.33, 0.06, 0.3, 0.16, -0.55]] as const) {
      c.save()
      c.translate(cx, fig.y + fig.h * cy); c.rotate(lean)
      const a = fig.w * rx * (0.7 + 0.3 * show), b = fig.w * ry * 1.35
      const g = c.createLinearGradient(-a, 0, a, 0)
      for (const [k, o] of [[0, 0.95], [0.25, 0.5], [0.5, 0.85], [0.75, 0.5], [1, 0.95]] as const) g.addColorStop(k, `rgba(255,${222 + k * 14},150,${(behind ? 0.6 : 1) * o})`)
      c.strokeStyle = g; c.globalAlpha = show
      for (const [d, lw] of [[1, 1.5], [0.955, 0.7]]) { c.lineWidth = lw * u; c.beginPath(); c.ellipse(0, 0, a * d, b * d, 0, behind ? Math.PI : 0, behind ? TAU : Math.PI); c.stroke() }
      list.forEach((p, i) => {
        if (i % 2 !== lane) return
        const at = p.x * TAU + t * speed, depth = Math.sin(at)
        if (depth < 0 !== behind) return
        const s = p.s * u * (0.86 + 0.26 * depth) * 1.9
        c.save()
        c.translate(Math.cos(at) * a, depth * b); c.rotate(-lean + Math.sin(p.ph) * 0.22 + (p.k === 1 ? 0 : t * 0.5))
        c.globalAlpha = show * (behind ? 0.8 : 1)
        c.drawImage(art[p.k], -s / 2, -s / 2, s, s)
        c.restore()
      })
      c.restore()
    }
  }

  /** Small blue flames that hover around her, each with its own breath. */
  private fires(c: CanvasRenderingContext2D, list: Mote[], art: Art, u: number, fig: Rect, behind: boolean, show: number) {
    const t = this.clock
    c.globalCompositeOperation = 'lighter'
    for (const p of list) {
      const at = p.x * TAU + t * 0.3, depth = Math.sin(at)
      if (depth < 0 !== behind) continue
      const x = fig.x + fig.w * (0.505 + 0.4 * Math.cos(at)), y = fig.y + fig.h * (0.2 + 0.09 * (p.k % 5) + 0.05 * depth + 0.012 * Math.sin(p.ph * 1.7))
      const s = p.s * u * (0.85 + 0.28 * depth) * (1 + 0.06 * Math.sin(p.ph * 3.1))
      c.globalAlpha = show * (0.84 + 0.16 * Math.sin(p.ph * 5))
      c.drawImage(art[(Math.floor(t * 13) + p.k * 3) % FLAMES], x - s / 2, y - s / 2, s, s)
      for (let e = 0; e < 3; e++) {  // embers rising from it
        const q = (t * 0.45 + e / 3 + p.x * 5) % 1, d = 3.4 * u * (1 - q)
        c.globalAlpha = show * 0.8 * (1 - q); c.fillStyle = '#9fd8ff'
        c.beginPath(); c.arc(x + Math.sin(q * 7 + e * 2 + p.k) * 6 * u, y - s * 0.2 - q * 30 * u, d / 2, 0, TAU); c.fill()
      }
    }
  }
}

/** The still picture on a wardrobe card. */
export function effectIcon(id: EffectId, size = 176): string {
  const PLACES: [number, number, number, number, number][] = {
    bubbles: [[0.42, 0.56, 0.58, 0, 0], [0.76, 0.28, 0.32, 0, 1], [0.2, 0.2, 0.22, 0, 1], [0.8, 0.78, 0.2, 0, 0]],
    roses: [[0.44, 0.55, 0.56, -0.4, 0], [0.75, 0.27, 0.36, 0.7, 1], [0.2, 0.22, 0.26, 1.9, 2], [0.8, 0.77, 0.24, -1.2, 1]],
    feathers: [[0.45, 0.5, 0.88, 0.3, 0], [0.76, 0.66, 0.48, 1.5, 1], [0.24, 0.24, 0.34, -0.7, 1]],
    foxfire: [[0.46, 0.5, 0.98, 0, 2], [0.8, 0.32, 0.46, 0, 6], [0.17, 0.3, 0.38, 0, 8]],
    orbit: [[0.27, 0.6, 0.52, 0, 1], [0.72, 0.4, 0.44, 0.2, 0], [0.5, 0.74, 0.24, 0, 0], [0.5, 0.26, 0.2, 0, 2]],
    crystals: [[0.4, 0.44, 0.62, 0.2, 0], [0.74, 0.7, 0.44, 0.35, 2], [0.76, 0.24, 0.32, 0, 1], [0.2, 0.8, 0.26, -0.5, 3]],
  }[id] as [number, number, number, number, number][]
  const art = artOf(id)
  return sprite(size, (c, s) => {
    const dark = id === 'foxfire' || id === 'orbit' || id === 'crystals' || id === 'bubbles'
    const g = c.createLinearGradient(0, 0, s * 0.4, s)
    if (dark) { g.addColorStop(0, '#5b4a8c'); g.addColorStop(1, '#a58bc4') } else if (id === 'roses') { g.addColorStop(0, '#b98fae'); g.addColorStop(1, '#e3bccb') } else { g.addColorStop(0, '#f1e6f2'); g.addColorStop(1, '#cdb6d8') }
    c.fillStyle = g; c.fillRect(0, 0, s, s)
    if (id === 'orbit') { c.save(); c.translate(s / 2, s / 2); c.rotate(-0.3); c.strokeStyle = 'rgba(255,228,160,.9)'; c.lineWidth = 2.4; c.beginPath(); c.ellipse(0, 0, s * 0.4, s * 0.17, 0, 0, TAU); c.stroke(); c.restore() }
    if (id === 'foxfire') c.globalCompositeOperation = 'lighter'
    for (const [x, y, z, r, k] of PLACES) { c.save(); c.translate(x * s, y * s); c.rotate(r); c.drawImage(art[k % art.length], -z * s / 2, -z * s / 2, z * s, z * s); c.restore() }
  }).toDataURL('image/png')
}
