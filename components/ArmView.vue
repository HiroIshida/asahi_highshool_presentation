<script setup lang="ts">
import { computed } from 'vue'
import { goal, gripper, gripperPoints, hitObstacle, joints, obstacles, start, thickness, type Pose } from '../lib/armMap'

// The two-joint arm among its obstacles, optionally with the start and goal postures.
const props = defineProps<{ pose: Pose; ends?: boolean }>()
const draw = (pose: Pose) => {
  const { elbow, hand } = joints(pose)
  const tool = `M${gripperPoints(pose).map(p => `${p.x} ${-p.y}`).join('L')}`
  return { elbow, hand, tool, link: `M0 0L${elbow.x} ${-elbow.y}L${hand.x} ${-hand.y}` }
}
const arm = computed(() => draw(props.pose))
const hit = computed(() => hitObstacle(props.pose))
const marks = [{ kind: 'start', text: 'スタート', arm: draw(start) }, { kind: 'goal', text: 'ゴール', arm: draw(goal) }]
</script>
<template>
  <svg class="arm-view" viewBox="-240 -240 480 480" role="img" aria-label="コの字のハンドが付いた2関節の腕と2つの障害物">
    <circle v-for="(o, i) in obstacles" :key="i" :class="['obstacle', `obstacle${i}`, { touched: hit === i }]"
      :cx="o.x" :cy="-o.y" :r="o.r" />
    <template v-if="ends">
      <g v-for="m in marks" :key="m.kind" :class="m.kind">
        <path class="ghost" :d="m.arm.link" />
        <path class="ghost hand" :d="m.arm.tool" />
        <text :x="m.arm.hand.x" :y="-m.arm.hand.y - 46">{{ m.text }}</text>
      </g>
    </template>
    <path class="link" :class="hit >= 0 && `hit${hit}`" :d="arm.link" :stroke-width="thickness * 2" />
    <path class="tool" :class="hit >= 0 && `hit${hit}`" :d="arm.tool" :stroke-width="gripper.thickness * 2" />
    <circle class="joint" r="13" />
    <circle class="joint" :cx="arm.elbow.x" :cy="-arm.elbow.y" r="11" />
  </svg>
</template>
