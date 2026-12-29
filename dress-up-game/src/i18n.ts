import { useSyncExternalStore } from 'react'

export type Lang = 'zh' | 'en'
export type Words = Record<Lang, string>

const zh = {
  title: '月下衣坊',
  page: '月下衣坊',
  description: '为她挑一身衣裳：发型、裙装、鞋履与饰品自由搭配，拍照留念。',
  switchTo: '切换到英文', switchMark: 'EN',
  untitled: '未命名穿搭',
  notStored: '浏览器禁止了本地存储，离开页面后搭配不会保留',
  offline: '已存到这台设备，断网也能玩',
  saved: '已收入搭配册',
  shareFailed: '没能打开分享，长按照片也可以保存',
  photoFailed: '照片生成失败，请再试一次',
  loadFailed: '有一件服饰没能加载，请检查网络后重试',
  actions: '搭配操作', save: '保存', shuffle: '随机', reset: '重置', photo: '拍照',
  book: '搭配册', openBook: '打开搭配册', closeBook: '关闭搭配册',
  emptyTitle: '还没有收藏的搭配', emptyNote: '为她换好衣服，点“保存”就会收进这里。',
  wear: (n: string) => `换上 ${n}`, remove: (n: string) => `删除 ${n}`,
  portrait: '照片', portraitOf: (n: string) => `${n} 的写真`, photoFile: (n: string) => `月下衣坊-${n}.png`,
  savePhoto: '保存照片', keepStyling: '继续搭配',
  figure: '当前穿搭的人物',
  wardrobe: '衣柜', openWardrobe: '展开衣柜', closeWardrobe: '收起衣柜', categories: '服饰分类', all: '全部',
  stars: (n: number) => `${n}星`,
  dress: '裙装', hair: '发型', shoes: '鞋履', accessory: '饰品', scene: '场景',
  head: '头饰', ears: '耳饰', neck: '颈饰', hand: '手持', back: '羽翼',
  install: '装到桌面', installRow: '把衣坊装到桌面', dismiss: '不再提示',
  guideTitle: '把衣坊放到桌面', guideNote: '全屏打开，断网也能换装。', gotIt: '知道了',
  iosShare: '点浏览器的分享按钮', iosShareNote: '没看到它的话，先点“···”', iosAdd: '往下滑，选“添加到主屏幕”', iosDone: '点右上角的“添加”',
  inappMore: '点右上角的“···”', inappOpen: '选“在浏览器打开”', inappAdd: '在浏览器里再点一次“装到桌面”',
  menuOpen: '打开浏览器的菜单', menuAdd: '选“添加到主屏幕”或“安装应用”', menuDone: '点“添加”，图标就到桌面了',
}
export type Text = typeof zh

const en: Text = {
  title: 'Moonlit Silks',
  page: 'Moonlit Silks',
  description: 'Choose her outfit: mix hairstyles, dresses, shoes and accessories, then take a portrait.',
  switchTo: 'Switch to Chinese', switchMark: '中',
  untitled: 'Untitled Look',
  notStored: 'Your browser blocks local storage, so looks won’t be kept after you leave.',
  offline: 'Saved to this device. You can play offline now.',
  saved: 'Added to your lookbook',
  shareFailed: 'Couldn’t open the share menu. Press and hold the photo to save it.',
  photoFailed: 'The photo didn’t come out. Please try again.',
  loadFailed: 'One of the pieces didn’t load. Check your connection and try again.',
  actions: 'Outfit actions', save: 'Save', shuffle: 'Shuffle', reset: 'Reset', photo: 'Photo',
  book: 'Lookbook', openBook: 'Open lookbook', closeBook: 'Close lookbook',
  emptyTitle: 'No looks saved yet', emptyNote: 'Dress her up, then tap “Save” to keep the look here.',
  wear: (n) => `Wear ${n}`, remove: (n) => `Delete ${n}`,
  portrait: 'Photo', portraitOf: (n) => `Portrait in ${n}`, photoFile: (n) => `Moonlit Silks - ${n}.png`,
  savePhoto: 'Save photo', keepStyling: 'Keep styling',
  figure: 'Her current outfit',
  wardrobe: 'Wardrobe', openWardrobe: 'Open wardrobe', closeWardrobe: 'Close wardrobe', categories: 'Categories', all: 'All',
  stars: (n) => `${n} stars`,
  dress: 'Dresses', hair: 'Hair', shoes: 'Shoes', accessory: 'Extras', scene: 'Scenes',
  head: 'Head', ears: 'Ears', neck: 'Neck', hand: 'Hand', back: 'Wings',
  install: 'Install', installRow: 'Add to home screen', dismiss: 'Don’t show again',
  guideTitle: 'Add to home screen', guideNote: 'Opens full screen and works offline.', gotIt: 'Got it',
  iosShare: 'Tap the browser’s share button', iosShareNote: 'Can’t see it? Tap “···” first', iosAdd: 'Scroll down to “Add to Home Screen”', iosDone: 'Tap “Add” at the top right',
  inappMore: 'Tap “···” at the top right', inappOpen: 'Choose “Open in browser”', inappAdd: 'Tap “Install” again there',
  menuOpen: 'Open the browser menu', menuAdd: 'Choose “Add to Home screen” or “Install app”', menuDone: 'Tap “Add” and the icon appears',
}
export const TEXT: Record<Lang, Text> = { zh, en }

const KEY = 'moonlit-atelier/lang'
const read = (): Lang | null => {
  try {
    const v = localStorage.getItem(KEY)
    return v === 'zh' || v === 'en' ? v : null
  } catch { return null }
}
let lang = read()
const watchers = new Set<() => void>()
const watch = (f: () => void) => { watchers.add(f); return () => { watchers.delete(f) } }

/** The page itself, its tab title and the name of the installed app follow the language too. */
function dressPage() {
  if (!lang) return
  const t = TEXT[lang]
  document.documentElement.lang = lang === 'zh' ? 'zh-CN' : 'en'
  document.title = t.page
  document.querySelector('meta[name=description]')?.setAttribute('content', t.description)
  document.querySelector('meta[name=apple-mobile-web-app-title]')?.setAttribute('content', t.title)
  const link = document.querySelector<HTMLLinkElement>('link[rel=manifest]')
  const file = lang === 'zh' ? './manifest.webmanifest' : './manifest.en.webmanifest'
  if (link && link.getAttribute('href') !== file) link.setAttribute('href', file)
}
dressPage()

export function setLang(next: Lang) {
  lang = next
  try { localStorage.setItem(KEY, next) } catch { /* private window: ask again next time */ }
  dressPage()
  watchers.forEach((f) => f())
}
/** null until the player has chosen. */
export const useChosenLang = () => useSyncExternalStore(watch, () => lang)
/** Language of everything on screen. */
export const useLang = (): Lang => useChosenLang() ?? 'zh'
export const useText = () => TEXT[useLang()]
/** For messages raised outside of rendering. */
export const text = () => TEXT[lang ?? 'zh']
