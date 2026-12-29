import { TEXT, setLang } from '../i18n'

/** First visit: the wardrobe drawer waits while the player picks a language. */
export function Welcome() {
  return (
    <section className="wardrobe welcome" aria-label="选择语言 · Choose a language">
      <h1><span lang="zh-CN">{TEXT.zh.title}</span><small lang="en">{TEXT.en.title}</small></h1>
      <div className="welcome-row">
        <button className="gold-btn" lang="zh-CN" onClick={() => setLang('zh')}>中文</button>
        <button className="gold-btn" lang="en" onClick={() => setLang('en')}>English</button>
      </div>
    </section>
  )
}
