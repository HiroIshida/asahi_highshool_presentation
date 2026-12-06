<script setup lang="ts">
import { computed, ref } from 'vue'
import { useNav } from '@slidev/client'
import record from '../lib/sqp-replan.json'
import { goal, limits, start, type Pose } from '../lib/armMap'
import { usePlayback } from '../lib/usePlayback'
import AngleMap from './AngleMap.vue'

// The goal moves elsewhere: the same experience is re-solved by SQP, one frame per iteration (computed in advance by sqp_replan/).
// "次の例" switches to the next goal.
const experienceRoute = record.experience as Pose[]
const seconds = 6 // the whole replay
const example = ref(0)
const newGoal = computed(() => record.cases[example.value]!.goal as Pose)
const frames = computed(() => record.cases[example.value]!.frames as Pose[][])
const solved = computed(() => record.cases[example.value]!.solved)
const rounds = computed(() => frames.value.length - 1)

const { isPrintMode } = useNav()
const position = ref(0)
const running = usePlayback((passed) => {
  position.value = Math.min(rounds.value, position.value + passed * rounds.value / seconds)
  return position.value < rounds.value
})
const round = computed(() => isPrintMode.value ? rounds.value : Math.floor(position.value))

const x = (p: Pose) => p[0] + limits[0]
const y = (p: Pose) => limits[1] - p[1]
const path = (points: Pose[]) => `M${points.map(p => `${x(p)} ${y(p)}`).join('L')}`
const experience = path(experienceRoute)
// every earlier iteration stays on the map like a haze: the older, the fainter (but never gone)
const past = computed(() => Array.from({ length: round.value }, (_, i) => ({
  d: path(frames.value[i]!),
  opacity: Math.max(0.08, 0.35 * 0.8 ** (round.value - 1 - i)),
})))
const now = computed(() => path(frames.value[round.value]!))
function play() {
  if (position.value >= rounds.value) reset()
  running.value = !running.value
}
function nextExample() {
  reset()
  example.value = (example.value + 1) % record.cases.length
}
function reset() {
  running.value = false
  position.value = 0
}
</script>
<template>
  <figure class="angle-lesson rrt-steps" @keydown.stop>
    <div class="panel">
      <AngleMap>
        <path class="experience" :d="experience" />
        <path v-for="line in past" :key="line.d" class="past" :d="line.d" :style="{ opacity: line.opacity }" />
        <path v-if="round" class="replanned" :d="now" />
        <circle class="end start" :cx="x(start)" :cy="y(start)" r="6" />
        <circle class="old-goal" :cx="x(goal)" :cy="y(goal)" r="6" />
        <circle class="end goal" :cx="x(newGoal)" :cy="y(newGoal)" r="6" />
      </AngleMap>
    </div>
    <figcaption>
      <p><i class="before" />RRTの経験</p>
      <p><i class="after" />SQPで解き直した道</p>
      <p class="result" aria-live="polite">{{ round === rounds && !solved ? 'ぶつかったまま：解けない' : '　' }}</p>
      <output aria-live="polite">例 {{ example + 1 }}／{{ record.cases.length }}　最適化 {{ round }}回目</output>
      <div class="interactive-controls">
        <button type="button" :aria-pressed="running" @click="play">{{ running ? '一時停止' : '開始' }}</button>
        <button type="button" @click="nextExample">次の例</button>
        <button type="button" @click="reset">リセット</button>
      </div>
    </figcaption>
  </figure>
</template>
