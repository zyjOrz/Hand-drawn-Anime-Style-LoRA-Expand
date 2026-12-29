import { createRoot } from 'react-dom/client'
import '@fontsource/zcool-xiaowei/400.css'
import '@fontsource/noto-serif-sc/500.css'
import '@fontsource/noto-serif-sc/600.css'
import './styles.css'
import { App } from './App'
import { takeNewVersion } from './pwa'

void takeNewVersion().then((reloading) => {
  if (!reloading) createRoot(document.getElementById('root')!).render(<App />)
})
