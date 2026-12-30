import { useRef, useState, type FormEvent, type KeyboardEvent } from 'react'
import { SCENES, nameOf } from '../data/items'
import { useLang, useText } from '../i18n'
import type { Look } from '../state/useWardrobe'
import { IconCheck, IconPen, IconTrash } from './icons'

interface Props { look: Look; onWear: () => void; onRename: (name: string) => void; onRemove: () => void }

/** One saved look: the picture puts it on, the name under it can be changed. */
export function LookCard({ look, onWear, onRename, onRemove }: Props) {
  const lang = useLang(), t = useText()
  const [naming, setNaming] = useState(false)
  const input = useRef<HTMLInputElement>(null)
  const plain = nameOf(look.outfit, lang), name = look.name ?? plain

  // Left empty or untouched, the look keeps the name of its dress and follows the language again.
  const keep = (e?: FormEvent) => {
    e?.preventDefault()
    const typed = input.current?.value.replace(/\s+/g, ' ').trim() ?? ''
    onRename(typed === plain ? '' : typed)
    setNaming(false)
  }
  const onKey = (e: KeyboardEvent<HTMLInputElement>) => {
    if (e.key !== 'Escape' || e.nativeEvent.isComposing) return
    e.stopPropagation() // only the name is given up, the lookbook stays open
    e.currentTarget.value = name
    setNaming(false)
  }

  return (
    <figure className="look">
      <button className="look-wear" onClick={onWear} aria-label={t.wear(name)}>
        <img src={look.image} alt="" style={{ backgroundImage: `url(${SCENES.find((s) => s.id === look.scene)?.thumb})` }} />
      </button>
      {naming ? (
        <form className="look-line" onSubmit={keep}>
          <input ref={input} defaultValue={name} placeholder={plain} maxLength={lang === 'zh' ? 16 : 30} aria-label={t.lookName} enterKeyHint="done" autoComplete="off" autoFocus
            onFocus={(e) => e.currentTarget.select()} onBlur={() => keep()} onKeyDown={onKey} />
          <button className="look-tool ok" aria-label={t.keepName} onPointerDown={(e) => e.preventDefault()} onMouseDown={(e) => e.preventDefault()}><IconCheck /></button>
        </form>
      ) : (
        <figcaption className="look-line">
          <button className="look-name" onClick={() => setNaming(true)} aria-label={t.rename(name)}><span>{name}</span><IconPen /></button>
          <button className="look-tool" onClick={onRemove} aria-label={t.remove(name)}><IconTrash /></button>
        </figcaption>
      )}
    </figure>
  )
}
