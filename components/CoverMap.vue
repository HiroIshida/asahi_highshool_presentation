<script setup lang="ts">
import { computed, ref } from 'vue'
import { useNav } from '@slidev/client'
import record from '../lib/sqp-replan.json'
import { cell, collides, limits, start, type Pose } from '../lib/armMap'
import AngleMap from './AngleMap.vue'

// A schematic: each experience covers the goals nearest to its own goal, and three of them cover the whole free map.
// Clicking "次へ" adds one experience and the region it covers.
const routes = record.experiences as Pose[][]
const ends = routes.map(route => route.at(-1)!)
// the same cells as the obstacles of the map (so that the colours stop exactly at the black), joined into vertical runs
const regions = (() => {
  const paths = routes.map(() => '')
  for (let a = -limits[0]; a < limits[0]; a += cell) {
    let run = { owner: -1, from: 0, count: 0 }
    const flush = () => {
      if (run.owner >= 0) paths[run.owner] += `M${a + limits[0]} ${limits[1] - run.from - run.count * cell}h${cell}v${run.count * cell}h${-cell}z`
    }
    for (let b = -limits[1]; b < limits[1]; b += cell) {
      const pose: Pose = [a + cell / 2, b + cell / 2]
      let owner = -1
      if (!collides(pose)) {
        owner = 0
        ends.forEach((end, i) => {
          if (Math.hypot(pose[0] - end[0], pose[1] - end[1]) < Math.hypot(pose[0] - ends[owner]![0], pose[1] - ends[owner]![1])) owner = i
        })
      }
      if (owner === run.owner) { run.count++; continue }
      flush()
      run = { owner, from: b, count: 1 }
    }
    flush()
  }
  return paths
})()

const { isPrintMode } = useNav()
const added = ref(0)
const shown = computed(() => isPrintMode.value ? routes.length : added.value)
const x = (p: Pose) => p[0] + limits[0]
const y = (p: Pose) => limits[1] - p[1]
const path = (points: Pose[]) => `M${points.map(p => `${x(p)} ${y(p)}`).join('L')}`
const lines = routes.map(path)

const next = () => { added.value = Math.min(routes.length, added.value + 1) }
const reset = () => { added.value = 0 }
</script>
<template>
  <figure class="angle-lesson rrt-steps cover-map" @keydown.stop>
    <div class="panel">
      <AngleMap :axis-labels="false">
        <path v-for="(d, i) in regions" :key="i" class="cover-region" :class="[`cover${i}`, { shown: shown > i }]" :d="d" />
        <template v-for="(line, i) in lines" :key="i">
          <template v-if="shown > i">
            <path class="experience" :d="line" />
            <circle class="old-goal" :cx="x(ends[i]!)" :cy="y(ends[i]!)" r="6" />
          </template>
        </template>
        <circle class="end start" :cx="x(start)" :cy="y(start)" r="6" />
      </AngleMap>
    </div>
    <figcaption>
      <p v-for="(_, i) in routes" :key="i" :class="{ off: shown <= i }"><i :class="`cover${i}`" />経験{{ i + 1 }}</p>
      <output aria-live="polite">{{ shown >= routes.length ? 'どこでも一瞬で解ける' : '　' }}</output>
      <div class="interactive-controls">
        <button type="button" :disabled="shown >= routes.length" @click="next">次へ</button>
        <button type="button" @click="reset">リセット</button>
      </div>
    </figcaption>
  </figure>
</template>
