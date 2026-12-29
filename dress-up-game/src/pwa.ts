import { useSyncExternalStore } from 'react'

/** How this device can put the game on its home screen. */
export type InstallWay = 'prompt' | 'ios' | 'inapp' | 'menu'
interface InstallEvent extends Event { prompt(): Promise<void>; userChoice: Promise<{ outcome: 'accepted' | 'dismissed' }> }

const HINT = 'moonlit-atelier/install-hint'
const ua = navigator.userAgent
export const isIOS = /iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1)
const isInApp = /MicroMessenger|QQ\/|Weibo|DingTalk|AlipayClient|aweme|BytedanceWebview|xhsdiscover/i.test(ua)
export const isInstalled = matchMedia('(display-mode: standalone)').matches || (navigator as { standalone?: boolean }).standalone === true

const store = {
  get: () => { try { return localStorage.getItem(HINT) } catch { return null } },
  set: (v: string) => { try { localStorage.setItem(HINT, v) } catch { /* private window: ask again next time */ } },
}
let offer: InstallEvent | null = null
let done = store.get() === 'installed'
let waited = false
let hidden = store.get() !== null
const watchers = new Set<() => void>()
const changed = () => watchers.forEach((f) => f())
const watch = (f: () => void) => { watchers.add(f); return () => { watchers.delete(f) } }

addEventListener('beforeinstallprompt', (e) => {
  e.preventDefault()
  offer = e as InstallEvent
  done = false // the browser only offers it when the game is not installed
  changed()
})
addEventListener('appinstalled', () => { offer = null; done = true; hidden = true; store.set('installed'); changed() })
// Android browsers without an install prompt still have a menu entry; give the prompt a moment to show up first.
setTimeout(() => { waited = true; changed() }, 3500)

function way(): InstallWay | null {
  if (isInstalled || done) return null
  if (offer) return 'prompt'
  if (isInApp) return 'inapp'
  if (isIOS) return 'ios'
  return waited && /Android/.test(ua) ? 'menu' : null
}
export const useInstall = () => ({ way: useSyncExternalStore(watch, way), hinted: useSyncExternalStore(watch, () => hidden) })
export function hideInstallHint() {
  hidden = true
  if (!store.get()) store.set('seen')
  changed()
}
export async function promptInstall() {
  const e = offer
  if (!e) return
  offer = null // each offer can be shown once
  await e.prompt()
  await e.userChoice
  hideInstallHint()
}

const canWork = import.meta.env.PROD && 'serviceWorker' in navigator

/** A version downloaded during the last visit takes over now, before anything is on screen. */
export async function takeNewVersion(): Promise<boolean> {
  if (!canWork) return false
  const waiting = (await navigator.serviceWorker.getRegistration().catch(() => undefined))?.waiting
  if (!waiting) return false
  return new Promise((resolve) => {
    const t = setTimeout(() => resolve(false), 2000)
    navigator.serviceWorker.addEventListener('controllerchange', () => { clearTimeout(t); resolve(true); location.reload() }, { once: true })
    waiting.postMessage('use-new-version')
  })
}

/** Keeps a full copy of the game on the device. Calls back once, when the first copy is complete. */
export async function keepOffline(onFirstCopy: () => void) {
  if (!canWork) return
  const first = !navigator.serviceWorker.controller
  try {
    const reg = await navigator.serviceWorker.register('./sw.js')
    if (first) navigator.serviceWorker.addEventListener('controllerchange', onFirstCopy, { once: true })
    if (isInstalled) void navigator.storage?.persist?.()
    let last = Date.now()
    document.addEventListener('visibilitychange', () => {
      if (document.hidden || Date.now() - last < 3_600_000) return
      last = Date.now()
      reg.update().catch(() => {})
    })
  } catch { /* the game simply stays online-only */ }
}
