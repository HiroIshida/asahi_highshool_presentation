import { defineRoutesSetup } from '@slidev/types'

// Preserve the original deck's index.html#slide-3 links in hash-router mode.
export default defineRoutesSetup(routes => [
  { path: '/slide-:no(\\d+)', redirect: to => ({ path: `/${to.params.no}`, query: to.query }) },
  ...routes,
])
