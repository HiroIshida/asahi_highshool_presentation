<script setup lang="ts">
import { computed } from 'vue'
import { goal, gripper, gripperPoints, hitObstacle, joints, obstacles, start, thickness, type Pose } from '../lib/armMap'

// The two-joint arm among its obstacles, optionally with the start and goal postures.
const props = withDefaults(defineProps<{
  pose?: Pose
  ends?: boolean
  startLabel?: string
  goalLabel?: string
}>(), { startLabel: 'スタート', goalLabel: 'ゴール' })
const draw = (pose: Pose) => {
  const { elbow, hand } = joints(pose)
  const tool = `M${gripperPoints(pose).map(p => `${p.x} ${-p.y}`).join('L')}`
  return { elbow, hand, tool, link: `M0 0L${elbow.x} ${-elbow.y}L${hand.x} ${-hand.y}` }
}
const arm = computed(() => props.pose ? draw(props.pose) : null)
const hit = computed(() => props.pose ? hitObstacle(props.pose) : -1)
const marks = computed(() => [
  { kind: 'start', text: props.startLabel, arm: draw(start), label: { x: 80, y: 80, lineY: 30 } },
  { kind: 'goal', text: props.goalLabel, arm: draw(goal), label: { x: -140, y: -180, lineY: -165 } },
])
</script>
<template>
  <svg class="arm-view" :class="{ 'ends-only': !pose }" viewBox="-240 -240 480 480" role="img" aria-label="コの字のハンドが付いた2関節の腕と3つの障害物">
    <circle v-for="(o, i) in obstacles" :key="i" :class="['obstacle', `obstacle${i}`, { touched: hit === i }]"
      :cx="o.x" :cy="-o.y" :r="o.r" />
    <template v-if="ends">
      <g v-for="m in marks" :key="m.kind" :class="m.kind">
        <path v-if="!pose" class="end-label-guide"
          :d="`M${m.label.x} ${m.label.lineY}L${m.arm.elbow.x} ${-m.arm.elbow.y}`" />
        <path class="ghost" :d="m.arm.link" />
        <path class="ghost hand" :d="m.arm.tool" />
        <circle v-if="!pose" class="end-joint" :cx="m.arm.elbow.x" :cy="-m.arm.elbow.y" r="11" />
        <text :x="pose ? m.arm.hand.x : m.label.x"
          :y="pose ? -m.arm.hand.y - 46 : m.label.y">{{ m.text }}</text>
      </g>
    </template>
    <template v-if="arm">
      <path class="link" :class="hit >= 0 && `hit${hit}`" :d="arm.link" :stroke-width="thickness * 2" />
      <path class="tool" :class="hit >= 0 && `hit${hit}`" :d="arm.tool" :stroke-width="gripper.thickness * 2" />
      <circle class="joint" :cx="arm.elbow.x" :cy="-arm.elbow.y" r="11" />
    </template>
    <circle class="joint" r="13" />
  </svg>
</template>
