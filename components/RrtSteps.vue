<script setup lang="ts">
import { computed, ref } from 'vue'
import { useNav } from '@slidev/client'
import { growPoseTree, limits, type Pose } from '../lib/armMap'
import { usePlayback } from '../lib/usePlayback'
import AngleMap from './AngleMap.vue'

// RRT on the map, one operation at a time; the rest can be played automatically.
const props = withDefaults(defineProps<{ seed?: number }>(), { seed: 26 })
const phases = ['ランダムに点を打つ', 'いちばん近い点を選ぶ', 'そこから少し枝を伸ばす', 'ぶつからなければ残す']
const tree = computed(() => growPoseTree(props.seed))
const last = computed(() => tree.value.trials.length * phases.length)

const { isPrintMode } = useNav()
const position = ref(0) // operations done so far
const speed = ref(0)
const running = usePlayback((passed) => {
  speed.value = Math.min(160, speed.value + passed * 25) // faster and faster
  position.value = Math.min(last.value, position.value + passed * speed.value)
  return position.value < last.value
})
const at = computed(() => isPrintMode.value ? last.value : Math.floor(position.value))
const done = computed(() => at.value >= last.value)
const phase = computed(() => at.value && !done.value ? (at.value - 1) % phases.length : -1)
const trial = computed(() => phase.value < 0 ? null : tree.value.trials[Math.floor((at.value - 1) / phases.length)]!)

const x = (p: Pose) => p[0] + limits[0]
const y = (p: Pose) => limits[1] - p[1]
const line = (a: Pose, b: Pose) => `M${x(a)} ${y(a)}L${x(b)} ${y(b)}`
const branches = computed(() => {
  const finished = Math.floor(at.value / phases.length)
  return tree.value.trials.slice(0, finished).filter(t => t.added)
    .map(t => line(tree.value.nodes[t.parent]!.pose, t.next)).join('')
    + (done.value ? line(tree.value.nodes.at(-2)!.pose, tree.value.nodes.at(-1)!.pose) : '')
})
const near = computed(() => trial.value ? tree.value.nodes[trial.value.parent]!.pose : null)
const route = computed(() => {
  if (!done.value || !tree.value.reached) return ''
  const points: string[] = []
  for (let i = tree.value.nodes.length - 1; i >= 0; i = tree.value.nodes[i]!.parent)
    points.push(`${x(tree.value.nodes[i]!.pose)} ${y(tree.value.nodes[i]!.pose)}`)
  return `M${points.join('L')}`
})

function next() {
  running.value = false
  position.value = Math.min(last.value, Math.floor(position.value) + 1)
}
function forward() {
  if (position.value >= last.value) reset()
  speed.value = 6
  running.value = !running.value
}
function reset() {
  running.value = false
  position.value = 0
}
</script>
<template>
  <figure class="angle-lesson rrt-steps" @keydown.stop>
    <div class="panel">
      <AngleMap ends>
        <path class="branches" :d="branches" />
        <path v-if="route" class="route" :d="route" />
        <template v-if="trial && near">
          <path v-if="phase === 1" class="reach" :d="line(near, trial.target)" />
          <path v-if="phase >= 2" class="candidate" :class="{ rejected: phase === 3 && !trial.added }" :d="line(near, trial.next)" />
          <circle v-if="phase >= 1" class="nearest" :cx="x(near)" :cy="y(near)" r="7" />
          <circle class="sample" :cx="x(trial.target)" :cy="y(trial.target)" r="7" />
          <path v-if="phase === 3 && !trial.added" class="cross"
            :d="`M${x(trial.next) - 8} ${y(trial.next) - 8}l16 16m0 -16l-16 16`" />
        </template>
      </AngleMap>
    </div>
    <figcaption>
      <ol>
        <li v-for="(text, i) in phases" :key="text" :class="{ current: phase === i }">{{ text }}</li>
      </ol>
      <output aria-live="polite">{{ done ? 'ゴールに到着' : trial && phase === 3 && !trial.added ? 'ぶつかるので捨てる' : '　' }}</output>
      <div class="interactive-controls">
        <button type="button" :disabled="done" @click="next">次へ</button>
        <button type="button" :aria-pressed="running" @click="forward">{{ running ? '一時停止' : '早送り' }}</button>
        <button type="button" @click="reset">リセット</button>
      </div>
    </figcaption>
  </figure>
</template>
