<script setup lang="ts">
import { computed, ref } from 'vue'
import { useNav } from '@slidev/client'
import { cell, columns, hitObstacle, limits, start, type Pose } from '../lib/armMap'
import { usePlayback } from '../lib/usePlayback'
import AngleMap from './AngleMap.vue'
import ArmView from './ArmView.vue'

// How the obstacles get onto the map: try postures one by one and paint those that touch.
const examples: Pose[] = [start, [80, 0], [160, 20], [80, 140]]
const rows = 2 * limits[1] / cell
const total = columns.length * rows
const seconds = 8

const { isPrintMode } = useNav()
const tried = ref(0) // examples tried one by one
const swept = ref(0) // cells painted by the sweep over the whole map
const running = usePlayback((passed) => {
  swept.value = Math.min(total, swept.value + passed * total / seconds)
  return swept.value < total
})
const painted = computed(() => isPrintMode.value ? total : Math.floor(swept.value))
const done = computed(() => painted.value >= total)
const column = computed(() => Math.min(columns.length - 1, Math.floor(painted.value / rows)))

/** While sweeping, joint 1 follows the painted columns and joint 2 swings up and down. */
const pose = computed<Pose>(() => {
  if (done.value) return start
  if (painted.value > 0) {
    const swing = (painted.value / rows / 6) % 2
    return [columns[column.value]!.a, Math.round(limits[1] * (swing < 1 ? 2 * swing - 1 : 3 - 2 * swing))]
  }
  return examples[Math.max(0, tried.value - 1)]!
})
const dots = computed(() => examples.slice(0, tried.value).map(p => ({
  x: p[0] + limits[0], y: limits[1] - p[1], obstacle: hitObstacle(p),
})))
const status = computed(() => {
  if (done.value) return '完成した地図'
  if (painted.value > 0) return '全部の角度を\n調べる'
  if (!tried.value) return '1組ずつ\n調べる'
  return hitObstacle(pose.value) < 0 ? '当たらない\n→ 白のまま' : '当たる\n→ 色をぬる'
})

function next() {
  running.value = false
  if (tried.value < examples.length && !swept.value) tried.value++
  else swept.value = Math.min(total, (Math.floor(swept.value / rows) + 4) * rows) // a few columns at a time
}
function forward() {
  if (swept.value >= total) reset()
  running.value = !running.value
}
function reset() {
  running.value = false
  tried.value = 0
  swept.value = 0
}
</script>
<template>
  <figure class="angle-lesson map-paint" @keydown.stop>
    <div class="panel"><span>腕</span><ArmView :pose="pose" /></div>
    <div class="panel">
      <span>角度の地図</span>
      <AngleMap :painted="painted">
        <rect v-if="painted > 0 && !done" class="cursor" :x="column * cell" y="0" :width="cell" height="300" />
        <circle v-for="(d, i) in dots" :key="i" class="tried" :class="d.obstacle >= 0 ? `obstacle${d.obstacle}` : 'free'"
          :cx="d.x" :cy="d.y" r="8" />
        <circle v-if="!done" class="now" :cx="pose[0] + limits[0]" :cy="limits[1] - pose[1]" r="12" />
      </AngleMap>
    </div>
    <figcaption>
      <output aria-live="polite">（{{ pose[0] }}°, {{ pose[1] }}°）<br /><span>{{ status }}</span></output>
      <div class="interactive-controls">
        <button type="button" :disabled="done" @click="next">次へ</button>
        <button type="button" :aria-pressed="running" @click="forward">{{ running ? '一時停止' : '早送り' }}</button>
        <button type="button" @click="reset">リセット</button>
      </div>
    </figcaption>
  </figure>
</template>
