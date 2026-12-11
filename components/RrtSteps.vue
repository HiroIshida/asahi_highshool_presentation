<script setup lang="ts">
import { computed, ref } from 'vue'
import { useNav } from '@slidev/client'
import { limits, rrtTree, type Pose } from '../lib/armMap'
import { usePlayback } from '../lib/usePlayback'
import AngleMap from './AngleMap.vue'

const props = defineProps<{ complete?: boolean }>()

// RRT on the map: the tree keeps growing, branch by branch, while it plays.
const tree = computed(() => rrtTree)
const last = computed(() => tree.value.trials.length)

const { isPrintMode } = useNav()
const position = ref(0) // trials done so far
const running = usePlayback((passed) => {
  position.value = Math.min(last.value, position.value + passed * 60)
  return position.value < last.value
})
const at = computed(() => props.complete || isPrintMode.value ? last.value : Math.floor(position.value))
const done = computed(() => at.value >= last.value)

const x = (p: Pose) => p[0] + limits[0]
const y = (p: Pose) => limits[1] - p[1]
const line = (a: Pose, b: Pose) => `M${x(a)} ${y(a)}L${x(b)} ${y(b)}`
const branches = computed(() =>
  tree.value.trials.slice(0, at.value).filter(t => t.added)
    .map(t => line(tree.value.nodes[t.parent]!.pose, t.next)).join('')
    + (done.value ? line(tree.value.nodes.at(-2)!.pose, tree.value.nodes.at(-1)!.pose) : ''))
const route = computed(() => {
  if (!done.value || !tree.value.reached) return ''
  const points: string[] = []
  for (let i = tree.value.nodes.length - 1; i >= 0; i = tree.value.nodes[i]!.parent)
    points.push(`${x(tree.value.nodes[i]!.pose)} ${y(tree.value.nodes[i]!.pose)}`)
  return `M${points.join('L')}`
})

function play() {
  if (position.value >= last.value) reset()
  running.value = !running.value
}
function reset() {
  running.value = false
  position.value = 0
}
</script>
<template>
  <figure class="angle-lesson" :class="{ 'rrt-steps': !complete }" @keydown.stop>
    <div class="panel">
      <AngleMap ends>
        <path class="branches" :d="branches" />
        <path v-if="route" class="route" :d="route" />
      </AngleMap>
    </div>
    <figcaption v-if="!complete">
      <output aria-live="polite">{{ done ? 'ゴールに到着' : '　' }}</output>
      <div class="interactive-controls">
        <button type="button" :aria-pressed="running" @click="play">{{ running ? '一時停止' : '開始' }}</button>
        <button type="button" @click="reset">リセット</button>
      </div>
    </figcaption>
  </figure>
</template>
