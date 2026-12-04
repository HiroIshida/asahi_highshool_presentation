import { defineConfig } from 'vite'
import { viteSingleFile } from 'vite-plugin-singlefile'
import { inlinePublicAssets } from './build/standalone.ts'

export default defineConfig({
  plugins: process.env.SLIDEV_STANDALONE === '1'
    ? [inlinePublicAssets(), viteSingleFile()]
    : [],
})
