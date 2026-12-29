import type { ReactNode } from 'react'
import type { InstallWay } from '../pwa'
import { IconAddHome, IconCheck, IconClose, IconGlobe, IconMore, IconShare } from './icons'

const STEPS: Record<Exclude<InstallWay, 'prompt'>, [icon: ReactNode, text: string, note?: string][]> = {
  ios: [
    [<IconShare />, '点浏览器的分享按钮', '没看到它的话，先点“···”'],
    [<IconAddHome />, '往下滑，选“添加到主屏幕”'],
    [<IconCheck />, '点右上角的“添加”'],
  ],
  inapp: [
    [<IconMore />, '点右上角的“···”'],
    [<IconGlobe />, '选“在浏览器打开”'],
    [<IconAddHome />, '在浏览器里再点一次“装到桌面”'],
  ],
  menu: [
    [<IconMore />, '打开浏览器的菜单'],
    [<IconAddHome />, '选“添加到主屏幕”或“安装应用”'],
    [<IconCheck />, '点“添加”，图标就到桌面了'],
  ],
}

export function InstallHint({ onInstall, onClose }: { onInstall: () => void; onClose: () => void }) {
  return (
    <div className="hint">
      <button className="hint-go" onClick={onInstall}><img src="./icons/icon-192.png" alt="" />装到桌面</button>
      <button className="hint-x" onClick={onClose} aria-label="不再提示"><IconClose /></button>
    </div>
  )
}

export function InstallGuide({ way, onClose }: { way: Exclude<InstallWay, 'prompt'>; onClose: () => void }) {
  return (
    <div className="sheet guide" role="dialog" aria-modal="true" aria-label="装到桌面">
      <img className="guide-icon" src="./icons/icon-192.png" alt="" />
      <h2>把衣坊放到桌面</h2>
      <p>全屏打开，断网也能换装。</p>
      <ol>
        {STEPS[way].map(([icon, text, note]) => <li key={text}><i>{icon}</i><span>{text}{note && <small>{note}</small>}</span></li>)}
      </ol>
      <button className="gold-btn" onClick={onClose}>知道了</button>
    </div>
  )
}
