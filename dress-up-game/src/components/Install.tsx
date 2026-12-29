import type { ReactNode } from 'react'
import { useText, type Text } from '../i18n'
import type { InstallWay } from '../pwa'
import { IconAddHome, IconCheck, IconClose, IconGlobe, IconMore, IconShare } from './icons'

const steps = (t: Text): Record<Exclude<InstallWay, 'prompt'>, [icon: ReactNode, text: string, note?: string][]> => ({
  ios: [[<IconShare />, t.iosShare, t.iosShareNote], [<IconAddHome />, t.iosAdd], [<IconCheck />, t.iosDone]],
  inapp: [[<IconMore />, t.inappMore], [<IconGlobe />, t.inappOpen], [<IconAddHome />, t.inappAdd]],
  menu: [[<IconMore />, t.menuOpen], [<IconAddHome />, t.menuAdd], [<IconCheck />, t.menuDone]],
})

export function InstallHint({ onInstall, onClose }: { onInstall: () => void; onClose: () => void }) {
  const t = useText()
  return (
    <div className="hint">
      <button className="hint-go" onClick={onInstall}><img src="./icons/icon-192.png" alt="" />{t.install}</button>
      <button className="hint-x" onClick={onClose} aria-label={t.dismiss}><IconClose /></button>
    </div>
  )
}

export function InstallGuide({ way, onClose }: { way: Exclude<InstallWay, 'prompt'>; onClose: () => void }) {
  const t = useText()
  return (
    <div className="sheet guide" role="dialog" aria-modal="true" aria-label={t.install}>
      <img className="guide-icon" src="./icons/icon-192.png" alt="" />
      <h2>{t.guideTitle}</h2>
      <p>{t.guideNote}</p>
      <ol>
        {steps(t)[way].map(([icon, text, note]) => <li key={text}><i>{icon}</i><span>{text}{note && <small>{note}</small>}</span></li>)}
      </ol>
      <button className="gold-btn" onClick={onClose}>{t.gotIt}</button>
    </div>
  )
}
