<script setup lang="ts">
import { computed, ref } from 'vue'
import { useNav } from '@slidev/client'
import { growPoseTree, limits, start, type Pose } from '../lib/armMap'
import { usePlayback } from '../lib/usePlayback'
import AngleMap from './AngleMap.vue'
import ArmView from './ArmView.vue'

// From the abstract map back to the robot: a point moving along the route, and the arm with it.
const props = withDefaults(defineProps<{ seed?: number }>(), { seed: 26 })
const seconds = 5

const path = computed(() => {
  const tree = growPoseTree(props.seed)
  const poses: Pose[] = []
  if (!tree.reached) return [start, start]
  for (let i = tree.nodes.length - 1; i >= 0; i = tree.nodes[i]!.parent) poses.unshift(tree.nodes[i]!.pose)
  return poses
})
const x = (p: Pose) => p[0] + limits[0]
const y = (p: Pose) => limits[1] - p[1]
const route = computed(() => `M${path.value.map(p => `${x(p)} ${y(p)}`).join('L')}`)

const { isPrintMode } = useNav()
const progress = ref(0)
const picked = ref<Pose | null>(null)
const running = usePlayback((passed) => {
  progress.value = Math.min(1, progress.value + passed / seconds)
  return progress.value < 1
})
const shown = computed(() => isPrintMode.value ? 1 : progress.value)
/** The posture at the point on the route, which moves at an even speed; or one touched on the map. */
const pose = computed<Pose>(() => {
  if (picked.value) return picked.value
  const lengths = path.value.slice(1).map((p, i) => Math.hypot(p[0] - path.value[i]![0], p[1] - path.value[i]![1]))
  let left = shown.value * lengths.reduce((a, b) => a + b, 0)
  let i = 0
  while (i < lengths.length - 1 && left > lengths[i]!) left -= lengths[i++]!
  const part = Math.min(1, left / (lengths[i] || 1))
  const from = path.value[i]!
  const to = path.value[i + 1]!
  return [from[0] + (to[0] - from[0]) * part, from[1] + (to[1] - from[1]) * part]
})

function toggle() {
  picked.value = null
  if (progress.value >= 1) progress.value = 0
  running.value = !running.value
}
function reset() {
  running.value = false
  progress.value = 0
  picked.value = null
}
function pick(chosen: Pose) {
  running.value = false
  picked.value = chosen
}
</script>
<template>
  <figure class="angle-lesson arm-map" @keydown.stop>
    <div class="panel">
      <span>角度の地図</span>
      <AngleMap ends @pick="pick">
        <path class="route" :d="route" />
        <circle class="now" :cx="x(pose)" :cy="y(pose)" r="9" />
      </AngleMap>
    </div>
    <div class="panel"><span>ロボット</span><ArmView :pose="pose" ends /></div>
    <figcaption>
      <p><i class="start" />スタート</p>
      <p><i class="goal" />ゴール</p>
      <p><i class="obstacle0" /><i class="obstacle1" />障害物</p>
      <div class="interactive-controls">
        <button type="button" :aria-pressed="running" @click="toggle">{{ running ? '一時停止' : '開始' }}</button>
        <button type="button" @click="reset">リセット</button>
      </div>
    </figcaption>
  </figure>
</template>
