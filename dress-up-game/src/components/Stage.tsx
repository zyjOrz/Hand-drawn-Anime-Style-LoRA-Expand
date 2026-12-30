import { useEffect, useImperativeHandle, useRef, type Ref } from 'react'
import { Compositor } from '../engine/Compositor'
import type { EffectId, Rect } from '../engine/effects'
import { Fx } from '../engine/fx'
import { FIGURE, layersFor, type Outfit } from '../data/items'
import { useText } from '../i18n'

export interface StageHandle {
  snapshot: () => HTMLCanvasElement | null
  celebrate: () => void
  /** The running effects, painted onto a photo in which she stands at `fig`. */
  effects: (c: CanvasRenderingContext2D, w: number, h: number, fig: Rect, behind: boolean) => void
}

export function Stage({ outfit, snow, effects, handle, onReady, onError }: { outfit: Outfit; snow: boolean; effects: readonly EffectId[]; handle: Ref<StageHandle>; onReady: () => void; onError: (m: string) => void }) {
  const t = useText()
  const figure = useRef<HTMLCanvasElement>(null)
  const overlay = useRef<HTMLCanvasElement>(null)
  const behind = useRef<HTMLCanvasElement>(null)
  const comp = useRef<Compositor>(null)
  const fx = useRef<Fx>(null)
  const first = useRef(true)

  useEffect(() => {
    const c = new Compositor(figure.current!, FIGURE.w, FIGURE.h)
    const f = new Fx(overlay.current!, behind.current!, () => {
      const r = figure.current!.getBoundingClientRect(), o = overlay.current!.getBoundingClientRect()
      return { x: r.left - o.left, y: r.top - o.top, w: r.width, h: r.height }
    })
    let burstFor = -1
    c.onSweep = (y, top, bottom) => {
      const r = figure.current!.getBoundingClientRect()
      const o = overlay.current!.getBoundingClientRect()
      const cx = r.left - o.left + r.width / 2
      f.band(cx, r.top - o.top + y * r.height, r.width * 0.3)
      const key = Math.round((top + bottom) * 1000)
      if (y > bottom - 0.02 && burstFor !== key) {
        burstFor = key
        f.burst(cx, r.top - o.top + ((top + bottom) / 2) * r.height, r.width * 0.32, ((bottom - top) / 2) * r.height)
      } else if (y < bottom - 0.1) burstFor = -1
    }
    comp.current = c
    fx.current = f
    first.current = true
    const ro = new ResizeObserver(f.resize)
    ro.observe(overlay.current!)
    return () => {
      ro.disconnect()
      c.destroy()
      f.destroy()
    }
  }, [])

  useEffect(() => {
    const initial = first.current
    comp.current!.setLayers(layersFor(outfit), !initial).then(
      () => {
        if (initial) {
          first.current = false
          onReady()
        }
      },
      (e: Error) => onError(e.message),
    )
  }, [outfit, onReady, onError])

  useEffect(() => { fx.current!.snow = snow }, [snow])
  useEffect(() => fx.current!.setEffects(effects), [effects])

  useImperativeHandle(handle, () => ({
    snapshot: () => comp.current?.settle() ?? null,
    celebrate: () => {
      const o = overlay.current!
      fx.current?.burst(o.clientWidth / 2, o.clientHeight * 0.42, o.clientWidth * 0.4, o.clientHeight * 0.3, 44)
    },
    effects: (c, w, h, fig, back) => fx.current?.paint(c, w, h, fig, back),
  }))

  return (
    <>
      <canvas ref={behind} className="fx fx-behind" aria-hidden="true" />
      <div className="figure">
        <canvas ref={figure} role="img" aria-label={t.figure} />
      </div>
      <canvas ref={overlay} className="fx" aria-hidden="true" />
    </>
  )
}
