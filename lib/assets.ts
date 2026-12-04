/** Keep component-owned public URLs working under `slidev build --base /talk/`. */
export function assetUrl(path?: string): string | undefined {
  if (!path || !path.startsWith('/') || path.startsWith('//')) return path
  return `${import.meta.env.BASE_URL}${path.slice(1)}`
}
