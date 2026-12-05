<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useNav } from '@slidev/client'
import { usePresentationActive } from '../lib/usePresentationActive'
import record from '../lib/tamp-growth.json'
import { assetUrl } from '../lib/assets'

// How the search tree of planning_demo grew (uv run planning-demo --slides ../public/assets).
const total = record.failures.length
const seconds = record.seconds
const rate = record.acceleration
// the pictures are tiles of one sheet, in the order of record.snaps
const sheet = '/assets/tamp-snaps.jpg'
const tile = { width: 352, height: 242, columns: 10 }
const rows = Math.ceil(record.snaps.length / tile.columns)
const failuresBy = [0]
for (const mark of record.failures) failuresBy.push(failuresBy[failuresBy.length - 1] + Number(mark))

const nodes = record.nodes.map(n => ({ ...n, px: 20 + n.x * 1392, py: n.depth ? 50 + n.depth * 40.5 : 30, firstChild: Infinity }))
for (const n of nodes) if (n.parent >= 0) nodes[n.parent].firstChild = Math.min(nodes[n.parent].firstChild, n.born)

const { isPrintMode } = useNav()
const active = usePresentationActive()
const progress = ref(0)
const running = ref(false)
// one attempt per second at first, so that the first choices can be followed, then faster and faster
const time = computed(() => isPrintMode.value || progress.value >= 1 ? total
  : Math.min(total, Math.floor(Math.expm1(rate * seconds * progress.value) / rate)))
const done = computed(() => time.value >= total)
const snap = computed(() => {
  let index = 0
  while (index + 1 < record.snaps.length && record.snaps[index + 1][0] <= time.value) index++
  const [attempt, node, result] = record.snaps[index]
  return { attempt, node: nodes[node], result,
    view: `${(index % tile.columns) * tile.width} ${Math.floor(index / tile.columns) * tile.height} ${tile.width} ${tile.height}` }
})
const visible = computed(() => nodes.filter(n => n.born <= time.value).map(n => ({
  ...n,
  from: n.parent >= 0 ? nodes[n.parent] : null,
  success: done.value && n.path,
  dead: n.failed > 0 && n.failed <= time.value && n.firstChild > time.value,
  fresh: !done.value && n.born > 0 && n.born > time.value - 1 - total * 0.01,
})).sort((a, b) => Number(a.success) - Number(b.success)))

watch([running, active], (_value, _old, onCleanup) => {
  if (!running.value || !active.value) { running.value = false; return }
  let before = performance.now()
  let frame = requestAnimationFrame(function tick(now) {
    progress.value = Math.min(1, progress.value + Math.max(0, now - before) / 1000 / seconds)
    before = now
    if (progress.value >= 1) running.value = false
    else frame = requestAnimationFrame(tick)
  })
  onCleanup(() => cancelAnimationFrame(frame))
})
function toggle() {
  if (progress.value >= 1) progress.value = 0
  running.value = !running.value
}
function reset() {
  running.value = false
  progress.value = 0
}
</script>
<template>
  <figure class="search-growth" @keydown.stop>
    <svg viewBox="0 0 1432 515" role="img" aria-label="開始から上から下へ枝が増えていく探索の木。最後に成功した計画が朱色になる">
      <template v-for="(n, i) in visible" :key="`edge${i}`">
        <line v-if="n.from" :x1="n.from.px" :y1="n.from.py" :x2="n.px" :y2="n.py" :class="{ success: n.success, fresh: n.fresh }" />
      </template>
      <template v-for="(n, i) in visible" :key="`node${i}`">
        <g :transform="`translate(${n.px} ${n.py})`" :class="{ success: n.success, fresh: n.fresh }">
          <template v-if="n.depth === 0"><circle class="start" r="28" /><text y="7">開始</text></template>
          <template v-else-if="n.depth === 1 || (n.success && n.label)"><circle class="choice" r="17" /><text y="8">{{ n.label }}</text></template>
          <path v-else-if="n.dead" class="dead" d="M-3-3l6 6m0-6l-6 6" />
          <circle v-else-if="n.kind === 'goal' && done" class="goal" r="9" />
          <circle v-else class="dot" :r="n.success || n.fresh ? 5 : 2.8" />
        </g>
      </template>
      <circle v-if="time > 0 && !done" class="here" :cx="snap.node.px" :cy="snap.node.py" r="15" />
    </svg>
    <div class="snapshot" :class="{ success: snap.result > 0, failure: snap.result < 0, solved: done }">
      <svg :viewBox="snap.view" role="img" aria-label="いま試している缶とロボットの腕">
        <image :href="assetUrl(sheet)" :width="tile.width * tile.columns" :height="tile.height * rows" />
      </svg>
      <b v-if="snap.attempt">{{ snap.attempt }}回目</b>
      <span v-if="snap.result" :key="snap.attempt">{{ snap.result > 0 ? '○' : '×' }}</span>
    </div>
    <figcaption>
      <output>計算 {{ time }}回　失敗 {{ failuresBy[time] }}回</output>
      <div class="interactive-controls">
        <button type="button" @click="toggle">{{ running ? '一時停止' : '再生' }}</button>
        <button type="button" @click="reset">リセット</button>
      </div>
    </figcaption>
  </figure>
</template>
