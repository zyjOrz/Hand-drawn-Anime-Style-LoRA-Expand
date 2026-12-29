import { useEffect, useRef, useState, type ComponentType, type PointerEvent } from 'react'
import { ACCESSORY_SLOTS, CATEGORIES, ITEMS, SCENES, categoryOf, type Category, type Outfit, type Slot } from '../data/items'
import { IconAccessory, IconChevron, IconDress, IconHair, IconScene, IconShoes } from './icons'

const ICON: Record<Category, ComponentType> = { hair: IconHair, dress: IconDress, shoes: IconShoes, accessory: IconAccessory, scene: IconScene }

interface Props {
  outfit: Outfit
  scene: string
  open: boolean
  onOpen: (open: boolean) => void
  onItem: (id: string) => void
  onScene: (id: string) => void
}

export function Wardrobe({ outfit, scene, open, onOpen, onItem, onScene }: Props) {
  const [cat, setCat] = useState<Category>('dress')
  const [slot, setSlot] = useState<Slot | 'all'>('all')
  const drag = useRef<{ y: number; moved: boolean } | null>(null)
  const items = ITEMS.filter((i) => categoryOf(i.slot) === cat && (cat !== 'accessory' || slot === 'all' || i.slot === slot))
  const worn = new Set(Object.values(outfit))
  const shelf = useRef<HTMLDivElement>(null)

  // Whatever is being worn is in view when a category opens.
  useEffect(() => {
    const box = shelf.current
    const card = box?.querySelector<HTMLElement>('[aria-pressed=true]')
    if (!box || !card) return
    const b = box.getBoundingClientRect()
    const c = card.getBoundingClientRect()
    // Only the shelf itself may move: scrollIntoView would also push the clipped stage around it.
    box.scrollBy(c.left + c.width / 2 - b.left - b.width / 2, open ? c.top + c.height / 2 - b.top - b.height / 2 : 0)
  }, [cat, slot, open])

  const down = (e: PointerEvent) => {
    drag.current = { y: e.clientY, moved: false }
    e.currentTarget.setPointerCapture(e.pointerId)
  }
  const move = (e: PointerEvent) => {
    const d = drag.current
    if (!d || d.moved) return
    const dy = e.clientY - d.y
    if (Math.abs(dy) > 24) {
      d.moved = true
      onOpen(dy < 0)
    }
  }
  const up = () => {
    if (drag.current && !drag.current.moved) onOpen(!open)
    drag.current = null
  }

  return (
    <section className={`wardrobe ${open ? 'is-open' : ''}`} aria-label="衣柜">
      <button className="handle" aria-expanded={open} aria-label={open ? '收起衣柜' : '展开衣柜'}
        onPointerDown={down} onPointerMove={move} onPointerUp={up} onPointerCancel={() => (drag.current = null)}
        onKeyDown={(e) => (e.key === 'Enter' || e.key === ' ') && (e.preventDefault(), onOpen(!open))}>
        <span className="handle-title">衣柜</span>
        <IconChevron />
      </button>
      <div className="tabs" role="tablist" aria-label="服饰分类">
        {CATEGORIES.map(({ id, label }) => {
          const Icon = ICON[id]
          return (
            <button key={id} role="tab" aria-selected={cat === id} className="tab" onClick={() => setCat(id)}>
              <span className="tab-gem"><Icon /></span>
              <span>{label}</span>
            </button>
          )
        })}
      </div>
      {cat === 'accessory' && (
        <div className="chips">
          {[{ id: 'all' as const, label: '全部' }, ...ACCESSORY_SLOTS].map((s) => (
            <button key={s.id} className="chip" aria-pressed={slot === s.id} onClick={() => setSlot(s.id)}>{s.label}</button>
          ))}
        </div>
      )}
      <div className={`shelf ${cat === 'scene' ? 'shelf-scenes' : ''}`} key={cat + slot} ref={shelf}
        onWheel={(e) => !open && (e.currentTarget.scrollLeft += e.deltaY)}>
        {cat === 'scene'
          ? SCENES.map((s) => (
              <button key={s.id} className="card" aria-pressed={scene === s.id} onClick={() => onScene(s.id)}>
                <span className="card-art card-scene"><img src={open ? s.src : s.thumb} alt="" draggable={false} /></span>
                <span className="card-name">{s.name}</span>
              </button>
            ))
          : items.map((i) => (
              <button key={i.id} className="card" data-stars={i.stars} aria-pressed={worn.has(i.id)} onClick={() => onItem(i.id)} title={i.note}>
                <span className="card-art"><img src={i.thumb} alt="" draggable={false} /></span>
                <span className="card-stars" aria-label={`${i.stars}星`}>{'★'.repeat(i.stars)}</span>
                <span className="card-name">{i.name}</span>
              </button>
            ))}
      </div>
    </section>
  )
}
