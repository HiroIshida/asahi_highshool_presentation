import { existsSync, readFileSync, statSync } from 'node:fs'
import { extname, resolve, sep } from 'node:path'
import type { Plugin } from 'vite'

const mime: Record<string, string> = {
  '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg', '.gif': 'image/gif', '.webp': 'image/webp', '.avif': 'image/avif',
  '.mp4': 'video/mp4', '.webm': 'video/webm', '.mp3': 'audio/mpeg', '.ogg': 'audio/ogg',
  '.woff': 'font/woff', '.woff2': 'font/woff2', '.ttf': 'font/ttf', '.ico': 'image/x-icon',
}

/** Vite inlines imported assets; this handles the public URLs used in Markdown/props. */
export function inlinePublicAssets(): Plugin {
  let publicDir = ''
  const cache = new Map<string, string>()

  function inline(value: string) {
    if ((!value.startsWith('/') && !value.startsWith('./')) || value.startsWith('//')) return value
    const url = new URL(value, 'https://assets.invalid/')
    const file = resolve(publicDir, `.${decodeURIComponent(url.pathname)}`)
    if (!file.startsWith(publicDir + sep) || !mime[extname(file)] || !existsSync(file) || !statSync(file).isFile()) return value
    if (!cache.has(file)) cache.set(file, `data:${mime[extname(file)]};base64,${readFileSync(file).toString('base64')}`)
    return cache.get(file)! + url.hash
  }

  function replaceUrls(code: string) {
    return code
      .replace(/(!\[[^\]]*\]\()((?:\/|\.\/)[^\s)]+)(?=[\s)])/g,
        (_match, prefix, value) => prefix + inline(value))
      .replace(/(^\s*\[[^\]]+\]:\s*)((?:\/|\.\/)[^\s]+)(?=\s|$)/gm,
        (_match, prefix, value) => prefix + inline(value))
      .replace(/(["'`])((?:\/|\.\/)[^"'`\n]+)\1/g, (match, quote, value) => {
        const replacement = inline(value)
        return replacement === value ? match : `${quote}${replacement}${quote}`
      })
      .replace(/url\(((?:\/|\.\/)[^\s)'"`]+)\)/g, (_match, value) => `url("${inline(value)}")`)
  }

  return {
    name: 'asahi:inline-public-assets',
    apply: 'build',
    enforce: 'pre',
    config: () => ({ build: { copyPublicDir: false } }),
    configResolved(config) { publicDir = resolve(config.publicDir || 'public') },
    outputOptions(output) {
      // Slidev splits vendor modules by default; a single-file build must not.
      const single = { ...output }
      delete single.manualChunks
      return single
    },
    transform(code, id) {
      if (id.includes('/node_modules/')) return
      // Slidev's extensionless virtual modules also contain image-preload URLs.
      if (!id.includes('/@slidev/') && !id.includes('__slidev_') && !/\.(md|vue|[cm]?[jt]s|json|css)(\?|$)/.test(id)) return
      const result = replaceUrls(code)
      if (result !== code) return { code: result, map: null }
    },
    transformIndexHtml: {
      order: 'post',
      handler(html) {
        const license = readFileSync(resolve(publicDir, 'licenses/NotoSansJP-OFL.txt'), 'utf8')
        return replaceUrls(html).replace('</head>', `<!-- Noto Sans JP font license\n${license.replaceAll('--', '—')}\n-->\n</head>`)
      },
    },
  }
}
