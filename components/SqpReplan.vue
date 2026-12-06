<script setup lang="ts">
import { computed, ref } from 'vue'
import { useNav } from '@slidev/client'
import record from '../lib/sqp-replan.json'
import { limits, start, type Pose } from '../lib/armMap'
import { usePlayback } from '../lib/usePlayback'
import AngleMap from './AngleMap.vue'

// The goal moves elsewhere: an experience (a route found by RRT) is re-solved by SQP, one frame per iteration
// (computed in advance by sqp_replan/). "次の例" switches to the next goal.
// scene: solvable = cases the first experience can be adapted to, unsolved = cases it cannot,
// library = the same unsolved goals, each with an added experience of its own group.
const props = withDefaults(defineProps<{ scene?: 'solvable' | 'unsolved' | 'library' }>(), { scene: 'solvable' })
const cases = computed(() => record.scenes[props.scene])
const seconds = 6 // the whole replay
const example = ref(0)
const current = computed(() => cases.value[example.value]!)
const newGoal = computed(() => current.value.goal as Pose)
const frames = computed(() => current.value.frames as Pose[][])
const solved = computed(() => current.value.solved)
const rounds = computed(() => frames.value.length - 1)
const library = computed(() => props.scene === 'library')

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
const experiences = (record.experiences as Pose[][]).map(route => ({ d: path(route), end: route.at(-1)! }))
const chosen = computed(() => experiences[current.value.experience]!)
const others = computed(() => library.value ? experiences.filter((_, i) => i !== current.value.experience) : [])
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
  example.value = (example.value + 1) % cases.value.length
}
function reset() {
  running.value = false
  position.value = 0
}
</script>
<template>
  <figure class="angle-lesson rrt-steps" @keydown.stop>
    <div class="panel">
      <AngleMap :axis-labels="false">
        <path v-for="other in others" :key="other.d" class="other-experience" :d="other.d" />
        <path class="experience" :d="chosen.d" />
        <path v-for="line in past" :key="line.d" class="past" :d="line.d" :style="{ opacity: line.opacity }" />
        <path v-if="round" class="replanned" :d="now" />
        <circle class="end start" :cx="x(start)" :cy="y(start)" r="6" />
        <circle class="old-goal" :cx="x(chosen.end)" :cy="y(chosen.end)" r="6" />
        <circle class="end goal" :cx="x(newGoal)" :cy="y(newGoal)" r="6" />
      </AngleMap>
    </div>
    <figcaption>
      <p><i class="before" />{{ library ? '選んだ経験' : 'RRTの経験' }}</p>
      <p v-if="library"><i class="other" />ほかの経験</p>
      <p><i class="after" />SQPで解き直した道</p>
      <p class="result" aria-live="polite">{{ round === rounds && !solved ? 'ぶつかったまま：解けない' : '　' }}</p>
      <output aria-live="polite">例 {{ example + 1 }}／{{ cases.length }}　最適化 {{ round }}回目</output>
      <div class="interactive-controls">
        <button type="button" :aria-pressed="running" @click="play">{{ running ? '一時停止' : '開始' }}</button>
        <button type="button" @click="nextExample">次の例</button>
        <button type="button" @click="reset">リセット</button>
      </div>
    </figcaption>
  </figure>
</template>
