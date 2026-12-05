<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useNav } from '@slidev/client'
import { collides, goal, gripper, gripperPoints, growPoseTree, joints, limits, obstacles, start, thickness, type Pose } from '../lib/armMap'
import { usePresentationActive } from '../lib/usePresentationActive'

const props = withDefaults(defineProps<{ seed?: number }>(), { seed: 5 })
const growSeconds = 4
const moveSeconds = 4

const tree = computed(() => growPoseTree(props.seed))
const path = computed(() => {
  const poses: Pose[] = []
  if (!tree.value.reached) return poses
  for (let i = tree.value.nodes.length - 1; i >= 0; i = tree.value.nodes[i]!.parent) poses.unshift(tree.value.nodes[i]!.pose)
  return poses
})

// the map: joint 1 to the right, joint 2 upwards, one unit per degree
const x = (a: number) => a + limits[0]
const y = (b: number) => limits[1] - b
const cell = 3
let blocked = ''
for (let a = -limits[0]; a < limits[0]; a += cell) {
  let from: number | null = null
  for (let b = -limits[1]; b <= limits[1]; b += cell) {
    const hit = b < limits[1] && collides([a + cell / 2, b + cell / 2])
    if (hit && from === null) from = b
    if (!hit && from !== null) {
      blocked += `M${x(a)} ${y(b)}h${cell}v${b - from}h${-cell}z`
      from = null
    }
  }
}

const { isPrintMode } = useNav()
const active = usePresentationActive()
const elapsed = ref(0)
const running = ref(false)
const picked = ref<Pose | null>(null)
const time = computed(() => isPrintMode.value ? growSeconds + moveSeconds : elapsed.value)
const finished = computed(() => time.value >= growSeconds + moveSeconds)
const count = computed(() => Math.max(1, Math.ceil(tree.value.nodes.length * Math.min(1, time.value / growSeconds))))
const found = computed(() => count.value >= tree.value.nodes.length && tree.value.reached)

const branches = computed(() => tree.value.nodes.slice(1, count.value).map((n) => {
  const from = tree.value.nodes[n.parent]!.pose
  return `M${x(from[0])} ${y(from[1])}L${x(n.pose[0])} ${y(n.pose[1])}`
}).join(''))
const route = computed(() => found.value ? `M${path.value.map(p => `${x(p[0])} ${y(p[1])}`).join('L')}` : '')

/** The pose shown by the arm: picked on the map, or moving along the route once it is found. */
const pose = computed<Pose>(() => {
  if (picked.value) return picked.value
  if (!found.value) return start
  // at an even speed along the route, whose edges differ in length
  const lengths = path.value.slice(1).map((p, i) => Math.hypot(p[0] - path.value[i]![0], p[1] - path.value[i]![1]))
  let left = Math.max(0, Math.min(1, (time.value - growSeconds) / moveSeconds)) * lengths.reduce((a, b) => a + b, 0)
  let i = 0
  while (i < lengths.length - 1 && left > lengths[i]!) left -= lengths[i++]!
  const part = Math.min(1, left / lengths[i]!)
  const from = path.value[i]!
  const to = path.value[i + 1]!
  return [from[0] + (to[0] - from[0]) * part, from[1] + (to[1] - from[1]) * part]
})
const drawArm = (p: Pose) => {
  const { elbow, hand } = joints(p)
  const tool = `M${gripperPoints(p).map(q => `${q.x} ${-q.y}`).join('L')}`
  return { elbow, hand, tool, d: `M0 0L${elbow.x} ${-elbow.y}L${hand.x} ${-hand.y}` }
}
const arm = computed(() => drawArm(pose.value))
const names = [{ kind: 'start', text: 'スタート', at: joints(start).hand }, { kind: 'goal', text: 'ゴール', at: joints(goal).hand }]
const hit = computed(() => collides(pose.value))

watch([running, active], (_value, _old, onCleanup) => {
  if (!running.value || !active.value) { running.value = false; return }
  let before = performance.now()
  let frame = requestAnimationFrame(function tick(now) {
    elapsed.value = Math.min(growSeconds + moveSeconds, elapsed.value + Math.min(0.1, Math.max(0, now - before) / 1000))
    before = now
    if (elapsed.value >= growSeconds + moveSeconds) running.value = false
    else frame = requestAnimationFrame(tick)
  })
  onCleanup(() => cancelAnimationFrame(frame))
})
function toggle() {
  picked.value = null
  if (finished.value) elapsed.value = 0
  running.value = !running.value
}
function reset() {
  running.value = false
  elapsed.value = 0
  picked.value = null
}
/** Touching the map poses the arm: one point of the map is one posture. */
function pick(event: PointerEvent) {
  if (event.type === 'pointermove' && !event.buttons) return
  const map = event.currentTarget as SVGSVGElement
  const matrix = map.getScreenCTM()
  if (!matrix) return
  const point = new DOMPoint(event.clientX, event.clientY).matrixTransform(matrix.inverse())
  const clamp = (v: number, limit: number) => Math.round(Math.max(-limit, Math.min(limit, v)))
  running.value = false
  picked.value = [clamp(point.x - limits[0], limits[0]), clamp(limits[1] - point.y, limits[1])]
}
</script>
<template>
  <figure class="arm-map" @keydown.stop>
    <div class="panel">
      <span>腕</span>
      <svg class="workspace" viewBox="-240 -240 480 480" role="img" aria-label="2つの関節を持つ腕と障害物">
        <circle v-for="o in obstacles" :key="o.x" class="blocked" :cx="o.x" :cy="-o.y" :r="o.r" />
        <template v-for="g in [{ kind: 'start', arm: drawArm(start) }, { kind: 'goal', arm: drawArm(goal) }]" :key="g.kind">
          <path class="ghost" :class="g.kind" :d="g.arm.d" />
          <path class="ghost hand" :class="g.kind" :d="g.arm.tool" />
        </template>
        <path class="link" :class="{ hit }" :d="arm.d" :stroke-width="thickness * 2" />
        <path class="tool" :class="{ hit }" :d="arm.tool" :stroke-width="gripper.thickness * 2" />
        <circle class="joint" r="13" />
        <circle class="joint" :cx="arm.elbow.x" :cy="-arm.elbow.y" r="11" />
        <text v-for="n in names" :key="n.kind" :class="n.kind" :x="n.at.x" :y="-n.at.y - 46">{{ n.text }}</text>
      </svg>
    </div>
    <div class="panel">
      <span>角度の地図</span>
      <svg class="map" viewBox="0 0 360 300" role="img" aria-label="横が関節1、縦が関節2の角度の地図。点を動かすと腕の姿勢が変わる"
        @pointerdown="pick" @pointermove="pick">
        <rect class="frame" width="360" height="300" />
        <path class="blocked" :d="blocked" />
        <path class="branches" :d="branches" />
        <path v-if="route" class="route" :d="route" />
        <circle class="end start" :cx="x(start[0])" :cy="y(start[1])" r="6" />
        <circle class="end goal" :cx="x(goal[0])" :cy="y(goal[1])" r="6" />
        <circle class="now" :class="{ hit }" :cx="x(pose[0])" :cy="y(pose[1])" r="8" />
        <text x="354" y="292" text-anchor="end">関節1 →</text>
        <text transform="translate(18 8) rotate(-90)" text-anchor="end">関節2 →</text>
      </svg>
    </div>
    <figcaption>
      <p><i class="start" />スタート</p>
      <p><i class="goal" />ゴール</p>
      <p><i class="blocked" />障害物</p>
      <div class="interactive-controls">
        <button type="button" :aria-pressed="running" @click="toggle">{{ running ? '一時停止' : '開始' }}</button>
        <button type="button" @click="reset">リセット</button>
      </div>
    </figcaption>
  </figure>
</template>
