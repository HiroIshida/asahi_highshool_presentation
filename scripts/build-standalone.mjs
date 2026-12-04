import { spawnSync } from 'node:child_process'
import { existsSync, renameSync, unlinkSync } from 'node:fs'
import { resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const examples = process.argv[2] === 'examples'
const root = fileURLToPath(new URL('..', import.meta.url))
const output = resolve(root, examples ? 'dist-standalone-examples' : 'dist-standalone')
const cli = fileURLToPath(import.meta.resolve('@slidev/cli/bin/slidev.mjs'))
const result = spawnSync(process.execPath, [
  cli, 'build', examples ? 'examples.md' : 'slides.md',
  '--out', output,
], {
  cwd: root,
  env: { ...process.env, SLIDEV_STANDALONE: '1' },
  stdio: 'inherit',
})
if (result.error) throw result.error
if (result.status !== 0) process.exit(result.status ?? 1)
// Slidev needs index.html for its build post-processing. Rename it afterwards.
renameSync(resolve(output, 'index.html'), resolve(output, 'slides.html'))
for (const name of ['404.html', '_redirects']) {
  const file = resolve(output, name)
  if (existsSync(file)) unlinkSync(file)
}
