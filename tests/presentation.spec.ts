import { expect, test, type Page } from '@playwright/test'

const lecture = 'http://127.0.0.1:4173'
const examples = 'http://127.0.0.1:4174'
const active = (page: Page) => page.locator('.slidev-page-active .beamer')

async function visit(page: Page, base: string, slide: number) {
  await page.goto(`${base}/#/${slide}`)
  await expect(active(page).locator('h1')).toBeVisible()
  await page.evaluate(() => document.fonts.ready)
}

test('講演の構成・リンク・画像・ナビゲーション', async ({ page }) => {
  const errors: string[] = []
  page.on('pageerror', error => errors.push(error.message))
  await visit(page, lecture, 1)
  await expect(active(page).locator('h1')).toHaveText('自己紹介：石田 寛和')
  await page.keyboard.press('PageDown')
  await expect(active(page).locator('h1')).toHaveText('SB Intuitionsのロボットチーム')
  expect(await active(page).locator('img').evaluate(el => (el as HTMLImageElement).naturalWidth)).toBeGreaterThan(0)
  await page.keyboard.press('PageDown')
  await expect(active(page).locator('h1')).toHaveText('東大大学院での研究（探索による方法）')
  await expect.poll(() => active(page).locator('video').evaluate(el => (el as HTMLVideoElement).currentTime)).toBeGreaterThan(0)
  await page.keyboard.press('PageDown')
  await expect(active(page).locator('h1')).toHaveText('東大大学院での研究（探索による方法）')
  await expect.poll(() => active(page).locator('video').evaluate(el => (el as HTMLVideoElement).currentTime)).toBeGreaterThan(0)
  await page.keyboard.press('PageDown')
  await expect(active(page).locator('h1')).toHaveText('SB Intuitionsでの研究（学習による方法）')
  await page.keyboard.press('PageDown')
  await expect(active(page).locator('h1')).toHaveText('SB Intuitionsでの研究（学習による方法）')
  await page.keyboard.press('PageDown')
  await expect(active(page).locator('h1')).toHaveText('ロボットを動かす2つの方法')
  await expect(active(page).locator('.page-count')).toHaveText('7 / 66')
  await expect(active(page).locator('.beamer-nav button')).toHaveText(['2つの方法', '探索という考え方', '探索で動かす', '学習で動かす', 'まとめ', '付録'])
  for (const title of ['探索で動かす', '囲碁AIの例（先を読んで行動を探索）', '少し難しい因数分解', '探索に必要なもの', 'ロボットでも探索が使われてきた', '例：冷蔵庫から青い缶を取り出す', 'ロボットが動くまで', '外界の認識', 'コンピュータ上での外界表現', '冷蔵庫の探索問題', '探索の木の展開', '探索して得られた計画', '枝の1本もまた探索問題（動作計画）']) {
    await page.keyboard.press('PageDown')
    await expect(active(page).locator('h1')).toHaveText(title)
    if (title === '外界の認識') // 再生開始を待ってから次へ進む
      await expect.poll(() => active(page).locator('video').evaluate(el => (el as HTMLVideoElement).currentTime)).toBeGreaterThan(0)
    if (title === '例：冷蔵庫から青い缶を取り出す' || title === '枝の1本もまた探索問題（動作計画）')
      await expect.poll(() => active(page).locator('video').evaluate(el => (el as HTMLVideoElement).currentTime)).toBeGreaterThan(0)
    if (title === '探索に必要なもの') await expect(active(page).locator('thead th')).toHaveText(['要素', '囲碁では', '数学では'])
  }
  await visit(page, lecture, 35)
  await expect.poll(() => active(page).locator('video').evaluate(el => (el as HTMLVideoElement).currentTime)).toBeGreaterThan(0)
  for (const title of ['ロボットの作業と探索の4要素', 'ロボットの動作生成を探索問題として表すのはとても難しい']) {
    await page.keyboard.press('PageDown')
    await expect(active(page).locator('h1')).toHaveText(title)
  }
  await visit(page, lecture, 58)
  for (const title of ['まとめ：ロボットを動かす2つの方法', '学習の課題：大量のデータ', '人間のように何でもできるロボット']) {
    await page.keyboard.press('PageDown')
    await expect(active(page).locator('h1')).toHaveText(title)
  }
  await visit(page, lecture, 64)
  await expect(active(page).locator('h1')).toHaveText('エンジン部品の組み立て')
  await expect(active(page).getByRole('link', { name: 'youtu.be/W0QetQnXU4Q', exact: true })).toHaveAttribute('href', 'https://www.youtube.com/watch?v=W0QetQnXU4Q')
  expect(await active(page).locator('img').evaluate(el => (el as HTMLImageElement).naturalWidth)).toBeGreaterThan(0)
  for (const title of ['人型ロボットの蹴りと宙返り', 'AIの発展']) {
    await page.keyboard.press('PageDown')
    await expect(active(page).locator('h1')).toHaveText(title)
  }
  expect(errors).toEqual([])
})

test('a video on another site is fetched only after a click and dropped on leave', async ({ page }) => {
  const requests: string[] = []
  await page.route('https://research.nvidia.com/**', route => {
    requests.push(route.request().url())
    return route.fulfill({ contentType: 'video/mp4', path: 'public/assets/fridge-branch.mp4' })
  })
  await visit(page, lecture, 52)
  await expect(active(page).locator('video')).toHaveCount(0)
  expect(requests).toEqual([])
  await active(page).getByRole('button', { name: /^動画を再生：/ }).click()
  await expect.poll(() => active(page).locator('video').evaluate(el => (el as HTMLVideoElement).currentTime)).toBeGreaterThan(0)
  await active(page).getByRole('button', { name: '前のスライド', exact: true }).click()
  await expect(page.locator('.external-video video')).toHaveCount(0)
})

test('腕の姿勢の操作', async ({ page }) => {
  await visit(page, lecture, 22)
  const point = active(page).locator('.space-point')
  const before = await point.getAttribute('cx')
  await active(page).getByRole('slider', { name: /関節1/ }).fill('120')
  await expect(point).not.toHaveAttribute('cx', before!)
})

test('configuration with one and three joints: one slider and one axis for each', async ({ page }) => {
  for (const [slide, joints] of [[21, 1], [23, 3]] as const) {
    await visit(page, lecture, slide)
    await expect(active(page).getByRole('slider')).toHaveCount(joints)
    const point = active(page).locator('.space-point')
    const before = await point.getAttribute('cx')
    await active(page).getByRole('slider', { name: /関節1/ }).fill('120')
    await expect(point).not.toHaveAttribute('cx', before!)
  }
})

test('angle map: obstacles are painted, RRT grows by itself, the arm follows the route', async ({ page }) => {
  test.setTimeout(60000) // plays the RRT and the SQP examples in turn
  const button = (name: string) => active(page).getByRole('button', { name, exact: true })
  await visit(page, lecture, 24)
  const painted = active(page).locator('.region.obstacle1')
  await expect(painted).toHaveAttribute('d', '')
  await button('次へ').click()
  await expect(active(page).locator('.tried')).toHaveCount(1)
  await button('早送り').click()
  await expect(painted).not.toHaveAttribute('d', '')
  await button('リセット').click()
  await expect(painted).toHaveAttribute('d', '')

  await active(page).getByRole('button', { name: '次のスライド', exact: true }).click()
  await expect(active(page).locator('h1')).toHaveText('動作計画のスタートとゴール')
  await expect(active(page).locator('.arm-view text')).toHaveText(['スタートの姿勢', 'ゴールの姿勢'])
  await expect(active(page).locator('.angle-map .endpoint-label')).toHaveText(['スタート', 'ゴール'])
  await expect(active(page).locator('.angle-map .end')).toHaveCount(2)

  await visit(page, lecture, 26)
  await button('開始').click()
  const route = active(page).locator('.route')
  await expect(route).toHaveCount(1, { timeout: 20000 })
  const completedRoute = await route.getAttribute('d')

  await visit(page, lecture, 27)
  const link = active(page).locator('.link')
  const before = await link.getAttribute('d')
  await button('開始').click()
  await expect(link).not.toHaveAttribute('d', before!)
  await button('リセット').click()
  await expect(link).toHaveAttribute('d', before!)

  await active(page).getByRole('button', { name: '次のスライド', exact: true }).click()
  await expect(active(page).locator('h1')).toHaveText('木の枝もまた木だった')
  await expect(active(page).locator('.branch-plan .branch')).toBeVisible()
  await expect(route).toHaveAttribute('d', completedRoute!)
  await expect(active(page).locator('.interactive-controls')).toHaveCount(0)

  await visit(page, lecture, 29)
  const tightened = active(page).locator('.angle-map .replanned')
  const result = active(page).locator('.result')
  await expect(tightened).toHaveCount(0)
  await button('開始').click()
  await expect(active(page).locator('output')).toHaveText('例 1／2　最適化 40回目', { timeout: 15000 })
  await expect(tightened).toHaveCount(1)
  await expect(result).toHaveText('　')
  const goal1 = await active(page).locator('.angle-map .end.goal').getAttribute('cx')
  await button('次の例').click()
  await expect(active(page).locator('output')).toHaveText('例 2／2　最適化 0回目')
  await expect(tightened).toHaveCount(0)
  await expect(active(page).locator('.angle-map .end.goal')).not.toHaveAttribute('cx', goal1!)

  // the experience cannot be adapted to these goals: the path keeps crossing an obstacle
  await visit(page, lecture, 30)
  await expect(active(page).locator('output')).toHaveText('例 1／4　最適化 0回目')
  await button('開始').click()
  await expect(result).toHaveText('ぶつかったまま：解けない', { timeout: 15000 })
  await button('次の例').click()
  await button('次の例').click()
  await expect(active(page).locator('output')).toHaveText('例 3／4　最適化 0回目')

  // with an added experience for each group, the same goals are solved
  await visit(page, lecture, 31)
  await expect(active(page).locator('.other-experience')).toHaveCount(2)
  await button('開始').click()
  await expect(active(page).locator('output')).toHaveText('例 1／4　最適化 40回目', { timeout: 15000 })
  await expect(result).toHaveText('　')
  await button('リセット').click()
  await expect(tightened).toHaveCount(0)

  // a schematic: three experiences, one by one, cover the whole map
  await visit(page, lecture, 32)
  const covered = active(page).locator('.cover-region.shown')
  await expect(covered).toHaveCount(0)
  for (const n of [1, 2, 3]) {
    await button('次へ').click()
    await expect(covered).toHaveCount(n)
  }
  await expect(active(page).locator('output')).toHaveText('どこでも一瞬で解ける')
  await button('リセット').click()
  await expect(covered).toHaveCount(0)
})

test('function fit: the line learns the examples and can be reset', async ({ page }) => {
  await visit(page, lecture, 40)
  const output = active(page).locator('output')
  await expect(output).toContainText('y = 0.5x + 8.0')
  await active(page).getByRole('button', { name: '学習', exact: true }).click()
  await expect(output).toContainText('y = 2.0x + 1.1', { timeout: 15000 })
  await active(page).getByRole('button', { name: 'リセット', exact: true }).click()
  await expect(output).toContainText('y = 0.5x + 8.0')
})

test('robot data: plays only after a click, and the angles follow the video', async ({ page }) => {
  await visit(page, lecture, 42)
  const data = active(page).locator('.robot-data')
  await expect(data).toHaveAttribute('data-sample', '0')
  expect(await data.locator('video').evaluate((v: HTMLVideoElement) => v.paused)).toBe(true)
  await data.getByRole('button', { name: '再生' }).click()
  await expect.poll(async () => Number(await data.getAttribute('data-sample'))).toBeGreaterThan(5)
  await data.getByRole('button', { name: '一時停止' }).click()
  expect(await data.locator('video').evaluate((v: HTMLVideoElement) => v.paused)).toBe(true)
  await data.getByRole('button', { name: 'リセット' }).click()
  await expect(data).toHaveAttribute('data-sample', '0')
})

test('囲碁の探索の木：段階表示とリセット', async ({ page }, testInfo) => {
  await visit(page, lecture, 9)
  const boards = active(page).locator('.go-board')
  await expect(boards).toHaveCount(1)
  const next = active(page).getByRole('button', { name: '次へ', exact: true })
  for (let i = 0; i < 5; i++) await next.click()
  await expect(next).toBeDisabled()
  await expect(boards).toHaveCount(10)
  await expect(active(page).locator('.go-value.chosen')).toHaveText('62%')
  await page.screenshot({ path: testInfo.outputPath('go-tree.png') })
  await active(page).getByRole('button', { name: 'リセット', exact: true }).click()
  await expect(boards).toHaveCount(1)
})

test('因数分解の探索の木：正しい枝の選択', async ({ page }, testInfo) => {
  await visit(page, lecture, 10)
  const next = active(page).getByRole('button', { name: '次へ', exact: true })
  const dead = active(page).locator('.factor-dead')
  await expect(dead).toHaveCount(0)
  await next.click()
  await expect(dead).toHaveText(['✕共通因数でくくる → 共通因数がない'])
  for (let i = 1; i < 9; i++) await next.click()
  await expect(next).toBeDisabled()
  await expect(dead).toHaveCount(6)
  await expect(active(page).locator('.proof-node.chosen')).toHaveText(['4x² を足して引く', '平方の形にまとめる', '和と差の積にする', '(x² + 2x + 2)(x² − 2x + 2)'])
  await page.screenshot({ path: testInfo.outputPath('factor.png') })
})

test('solution videos advance one step at a time and play', async ({ page }) => {
  await visit(page, lecture, 19)
  const figure = active(page).locator('.solution-steps')
  await expect(figure.locator('img')).toHaveAttribute('alt', '最初の状態')
  const next = figure.getByRole('button', { name: '次へ', exact: true })
  for (let i = 0; i < 4; i++) {
    await next.click()
    // wait for playback so that leaving the video does not interrupt play()
    await expect.poll(() => figure.locator('video').evaluate((v: HTMLVideoElement) => v.currentTime)).toBeGreaterThan(0)
  }
  await expect(next).toBeDisabled()
  await expect(figure.locator('output')).toContainText('青い缶を取り出す')
})

test('search tree grows only after play, and stops at the end of a reset', async ({ page }) => {
  await visit(page, lecture, 18)
  const figure = active(page).locator('.search-growth')
  const count = figure.locator('output')
  await expect(count).toContainText('計算 0回')
  await figure.getByRole('button', { name: '再生', exact: true }).click()
  await expect(count).not.toContainText('計算 0回')
  await figure.getByRole('button', { name: 'リセット', exact: true }).click()
  await expect(count).toContainText('計算 0回')
})

test('旧HTMLのフラグメントリンク・全画面', async ({ page }) => {
  await page.goto(`${lecture}/index.html#slide-3`)
  await expect(active(page).locator('.page-count')).toHaveText('3 / 66')
  await active(page).getByRole('button', { name: '全画面を切り替え' }).click()
  await expect.poll(() => page.evaluate(() => !!document.fullscreenElement)).toBe(true)
  await active(page).getByRole('button', { name: '全画面を切り替え' }).click()
  await expect.poll(() => page.evaluate(() => !!document.fullscreenElement)).toBe(false)
})

test('YouTubeはクリック時に読み込み、離れると停止', async ({ page }) => {
  // Test our embed lifecycle independently of YouTube availability / consent UI.
  await page.route('https://www.youtube.com/embed/**', route => route.fulfill({ contentType: 'text/html', body: '<p>Video test fixture</p>' }))
  for (const [slide, id] of [[64, 'W0QetQnXU4Q'], [65, 'JZllfrHRc4g']] as const) {
    await visit(page, lecture, slide)
    await expect(page.locator('.youtube-player iframe')).toHaveCount(0)
    await active(page).getByRole('button', { name: /^動画を再生：/ }).click()
    await expect(active(page).locator('iframe')).toHaveAttribute('src', new RegExp(`/embed/${id}\\?autoplay=1`))
    await active(page).getByRole('button', { name: '前のスライド', exact: true }).click()
    await expect(page.locator('.youtube-player iframe')).toHaveCount(0)
  }
})

for (const [base, count, name] of [[lecture, 66, '講演'], [examples, 12, '機能サンプル']] as const) {
  test(`${name}の全ページ：16:9の組版・素材・実行エラー`, async ({ page }, testInfo) => {
    const errors: string[] = []
    page.on('pageerror', error => errors.push(error.message))
    for (let i = 1; i <= count; i++) {
      await visit(page, base, i)
      const overflow = await active(page).locator('.beamer-content').evaluate(el => {
        const bounds = el.getBoundingClientRect()
        return [...el.children].filter(child => {
          const r = child.getBoundingClientRect()
          return r.right > bounds.right + 2 || r.bottom > bounds.bottom + 2 || r.left < bounds.left - 2
        }).map(child => child.textContent?.slice(0, 80))
      })
      expect(overflow, `slide ${i}`).toEqual([])
      await expect(active(page).locator('.page-count')).toHaveText(`${i} / ${count}`)
      const images = await active(page).locator('img').evaluateAll(elements => elements.every(el => (el as HTMLImageElement).naturalWidth > 0))
      expect(images, `images on slide ${i}`).toBe(true)
      await page.screenshot({ path: testInfo.outputPath(`slide-${i}.png`) })
    }
    expect(errors).toEqual([])
  })
}

test('数式・全7種類のブロック・カラム・段階表示', async ({ page }) => {
  const kinds = [['definition'], ['theorem', 'proof'], ['lemma', 'example'], ['remark', 'alert']]
  for (let i = 0; i < kinds.length; i++) {
    await visit(page, examples, i + 1)
    for (const kind of kinds[i]) await expect(active(page).locator(`[data-kind="${kind}"]`)).toBeVisible()
    if (i < 3) expect(await active(page).locator('.katex').count()).toBeGreaterThan(0)
    await expect(active(page).locator('.katex-error')).toHaveCount(0)
  }
  await visit(page, examples, 5)
  await expect(active(page).locator('.beamer-column')).toHaveCount(2)
  await visit(page, examples, 6)
  const item = active(page).getByText('観測', { exact: true })
  await expect(item).toHaveCSS('opacity', '0')
  await page.keyboard.press('ArrowRight')
  await expect(item).toHaveCSS('opacity', '1')
  await expect(active(page).locator('.page-count')).toHaveText('6 / 12')
})

test('グラフのパラメータ操作とキー入力', async ({ page }) => {
  await visit(page, examples, 7)
  const curve = active(page).locator('.plot-curve')
  const original = await curve.getAttribute('d')
  const slider = active(page).getByRole('slider', { name: /振幅/ })
  await slider.fill('1.5')
  await expect(curve).not.toHaveAttribute('d', original!)
  await slider.focus()
  await page.keyboard.press('ArrowRight')
  await expect(slider).toHaveValue('1.6')
  await expect(active(page).locator('.page-count')).toHaveText('7 / 12')
  const changed = await curve.getAttribute('d')
  await active(page).getByRole('slider', { name: /周波数/ }).fill('2')
  await expect(curve).not.toHaveAttribute('d', changed!)
})

test('シミュレーションの開始・停止・リセット・退出', async ({ page }) => {
  await visit(page, examples, 8)
  const bob = active(page).locator('.pendulum-bob')
  const original = await bob.getAttribute('cx')
  await active(page).getByRole('button', { name: '開始', exact: true }).click()
  await expect(bob).not.toHaveAttribute('cx', original!)
  await active(page).getByRole('button', { name: '一時停止', exact: true }).click()
  const paused = await bob.getAttribute('cx')
  await page.waitForTimeout(150)
  await expect(bob).toHaveAttribute('cx', paused!)
  await active(page).getByRole('button', { name: 'リセット', exact: true }).click()
  await expect(bob).toHaveAttribute('cx', original!)
  await expect(active(page).locator('.simulation-time')).toHaveText('t = 0.0 s')
  await active(page).getByRole('button', { name: '開始', exact: true }).click()
  await active(page).getByRole('button', { name: '次のスライド', exact: true }).click()
  await active(page).getByRole('button', { name: '前のスライド', exact: true }).click()
  await expect(active(page).getByRole('button', { name: '開始', exact: true })).toBeVisible()
})

test('ローカル動画の再生・退出時の停止', async ({ page }) => {
  await visit(page, examples, 9)
  const video = active(page).locator('video')
  await video.evaluate(async el => { await (el as HTMLVideoElement).play() })
  await expect.poll(() => video.evaluate(el => (el as HTMLVideoElement).currentTime)).toBeGreaterThan(0.1)
  const handle = await video.elementHandle()
  await active(page).getByRole('button', { name: '次のスライド', exact: true }).click()
  expect(await handle!.evaluate(el => (el as HTMLVideoElement).paused)).toBe(true)
})

test('外部埋め込みの読み込み・リンク・退出', async ({ page }) => {
  await page.route('https://www.youtube.com/embed/**', route => route.fulfill({ contentType: 'text/html', body: '<p>Embed test fixture</p>' }))
  await visit(page, examples, 11)
  await expect(active(page).locator('iframe')).toHaveCount(0)
  await active(page).getByRole('button', { name: 'Generalistの動画ページを表示' }).click()
  await expect(active(page).locator('iframe')).toHaveAttribute('src', 'https://www.youtube.com/embed/EP_8DAHyqMM')
  await expect(active(page).getByRole('link')).toHaveAttribute('target', '_blank')
  await active(page).getByRole('button', { name: '前のスライド', exact: true }).click()
  await expect(page.locator('.external-embed iframe')).toHaveCount(0)
})

test('スライド一覧サイドバーの開閉と移動', async ({ page }) => {
  const errors: string[] = []
  page.on('pageerror', error => errors.push(error.message))
  await visit(page, lecture, 8)
  const sidebar = page.locator('.slide-sidebar')
  await expect(sidebar).toBeHidden()
  await active(page).getByRole('button', { name: 'スライド一覧を切り替え' }).click()
  await expect(sidebar).toBeVisible()
  await expect(sidebar.locator('li[aria-current="true"] .thumb .beamer')).toBeVisible()
  const total = Number((await active(page).locator('.page-count').textContent())!.split('/')[1])
  await expect(sidebar.locator('li[data-no]')).toHaveCount(total)
  await sidebar.getByRole('button', { name: '5ページへ移動', exact: true }).click()
  await expect(active(page).locator('.page-count')).toHaveText(`5 / ${total}`)
  await sidebar.getByRole('button', { name: 'スライド一覧を閉じる' }).click()
  await expect(sidebar).toBeHidden()
  expect(errors).toEqual([])
})
