import { createHash } from 'node:crypto'
import { readdirSync, readFileSync, writeFileSync } from 'node:fs'
import { join, relative } from 'node:path'
import { defineConfig, type Plugin } from 'vite'
import react from '@vitejs/plugin-react'

/** Writes dist/sw.js with the list of files the game needs to run without a network. */
function offline(): Plugin {
  const walk = (dir: string): string[] => readdirSync(dir, { withFileTypes: true }).flatMap((f) => (f.isDirectory() ? walk(join(dir, f.name)) : [join(dir, f.name)]))
  return {
    name: 'offline',
    apply: 'build',
    closeBundle() {
      const files = walk('dist').map((f) => relative('dist', f).replaceAll('\\', '/'))
      // The Chinese fonts come as hundreds of slices. All text is known in advance, so keep only the slices it uses.
      const text = new Set([...walk('src').filter((f) => /\.tsx?$/.test(f)), 'index.html'].flatMap((f) => [...readFileSync(f, 'utf8')]).map((c) => c.codePointAt(0)!))
      const fonts = new Set<string>()
      for (const css of files.filter((f) => f.endsWith('.css'))) {
        for (const [face] of readFileSync(join('dist', css), 'utf8').matchAll(/@font-face\{[^}]*\}/g)) {
          const file = face.match(/([\w.-]+\.woff2)/)?.[1]
          const ranges = face.match(/unicode-range:([^;}]*)/)?.[1].split(',').map((r) => {
            const [a, b] = r.trim().slice(2).split('-')
            return [parseInt(a.replaceAll('?', '0'), 16), parseInt((b ?? a).replaceAll('?', 'F'), 16)]
          })
          if (file && (!ranges || [...text].some((c) => ranges.some(([a, b]) => c >= a && c <= b)))) fonts.add(file)
        }
      }
      const list: Record<string, string> = {}
      for (const f of files) {
        if (f === 'sw.js' || f.startsWith('shots/') || /\.woff2?$/.test(f) && !fonts.has(f.split('/').pop()!)) continue
        // Static hosts redirect /index.html to /, and a redirected answer may not open a page, so it is stored as "./".
        list[f === 'index.html' ? './' : f] = createHash('sha256').update(readFileSync(join('dist', f))).digest('hex').slice(0, 12)
      }
      const files_ = JSON.stringify(list)
      const sw = readFileSync('pwa/sw.js', 'utf8')
      const version = createHash('sha256').update(files_ + sw).digest('hex').slice(0, 12)
      writeFileSync('dist/sw.js', sw.replace('__FILES__', () => files_).replace('__VERSION__', version))
      const size = Object.keys(list).reduce((n, f) => n + readFileSync(join('dist', f === './' ? 'index.html' : f)).length, 0)
      console.log(`offline: ${Object.keys(list).length} files, ${(size / 1e6).toFixed(1)} MB, version ${version}`)
    },
  }
}

export default defineConfig({
  base: './', // works at a domain root and in a sub-folder such as GitHub Pages
  plugins: [react(), offline()],
  server: { port: 5173, watch: { ignored: ['**/artgen/**'] } },
  optimizeDeps: { entries: ['index.html'] },
})
