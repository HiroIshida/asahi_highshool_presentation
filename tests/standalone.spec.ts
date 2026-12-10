import { expect, test, type Page } from '@playwright/test'
import { copyFile, mkdtemp, rm } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { pathToFileURL } from 'node:url'

const active = (page: Page) => page.locator('.slidev-page-active .beamer')

for (const [directory, count] of [['dist-standalone', 61], ['dist-standalone-examples', 12]] as const) {
  test(`${directory}: HTMLだけを別フォルダへ移し、オフラインで全ページを開く`, async ({ page, context }, testInfo) => {
    const isolated = await mkdtemp(join(tmpdir(), 'asahi-standalone-'))
    const file = join(isolated, 'slides.html')
    const url = pathToFileURL(file).href
    await copyFile(`${directory}/slides.html`, file)
    await context.setOffline(true)
    const resources: string[] = []
    const errors: string[] = []
    page.on('request', request => {
      if (!request.isNavigationRequest() && !request.url().startsWith('data:') && !request.url().startsWith('blob:')) resources.push(request.url().slice(0, 200))
    })
    page.on('pageerror', error => errors.push(error.message))

    try {
      for (let slide = 1; slide <= count; slide++) {
        await page.goto(`${url}#/${slide}`)
        await expect(active(page).locator('.page-count')).toHaveText(`${slide} / ${count}`)
        await page.evaluate(() => document.fonts.ready)
        await expect.poll(() => active(page).locator('img').evaluateAll(images => images.every(image => (image as HTMLImageElement).naturalWidth > 0)), { message: `images on slide ${slide}` }).toBe(true)
        await expect(active(page).locator('.katex-error')).toHaveCount(0)
        if (directory.endsWith('examples') && slide === 1) await expect(active(page).locator('.katex-display')).toBeVisible()
      }

      if (directory === 'dist-standalone') {
        await page.goto(`${url}#/59`)
        await page.keyboard.press('ArrowRight')
        await expect(active(page).locator('h1')).toHaveText('人型ロボットの蹴りと宙返り')
        await active(page).getByRole('button', { name: '付録', exact: true }).click()
        await expect(active(page).locator('.page-count')).toHaveText('57 / 61')
        await page.goto(`${url}#/59`)
        await expect(active(page).getByRole('link', { name: 'youtu.be/W0QetQnXU4Q', exact: true })).toHaveAttribute('href', 'https://www.youtube.com/watch?v=W0QetQnXU4Q')
      }
      else {
        await page.goto(`${url}#/7`)
        const curve = active(page).locator('.plot-curve')
        const original = await curve.getAttribute('d')
        await active(page).getByRole('slider', { name: /振幅/ }).fill('1.8')
        await expect(curve).not.toHaveAttribute('d', original!)
        await page.goto(`${url}#/8`)
        const bob = active(page).locator('.pendulum-bob')
        const position = await bob.getAttribute('cx')
        await active(page).getByRole('button', { name: '開始', exact: true }).click()
        await expect(bob).not.toHaveAttribute('cx', position!)
        await active(page).getByRole('button', { name: '一時停止', exact: true }).click()
        await page.goto(`${url}#/9`)
        const video = active(page).locator('video')
        await video.evaluate(async element => { await (element as HTMLVideoElement).play() })
        await expect.poll(() => video.evaluate(element => (element as HTMLVideoElement).currentTime)).toBeGreaterThan(0.1)
      }
      await page.screenshot({ path: testInfo.outputPath('standalone.png') })
      expect(resources, 'The HTML must not load any other local files or remote resources').toEqual([])
      expect(errors).toEqual([])
    }
    finally {
      await page.close()
      await rm(isolated, { recursive: true, force: true })
    }
  })
}

test('単一HTMLでも従来どおりYouTubeを埋め込み、退出時に停止', async ({ page }) => {
  await page.route('https://www.youtube.com/embed/**', route => route.fulfill({ contentType: 'text/html', body: '<p>Video test fixture</p>' }))
  await page.goto(`${pathToFileURL(join(process.cwd(), 'dist-standalone/slides.html')).href}#/59`)
  await active(page).getByRole('button', { name: /^動画を再生：/ }).click()
  await expect(active(page).locator('iframe')).toHaveAttribute('src', /youtube\.com\/embed\/W0QetQnXU4Q\?autoplay=1/)
  await active(page).getByRole('button', { name: '次のスライド', exact: true }).click()
  await expect(page.locator('.youtube-player iframe')).toHaveCount(0)
})
