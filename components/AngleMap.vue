<script setup lang="ts">
import { cell, columns, goal, limits, start, type Pose } from '../lib/armMap'

// The map of the two joint angles: joint 1 to the right, joint 2 upwards, one unit per degree.
const props = withDefaults(defineProps<{
  /** How many cells (column by column, from the left and from the bottom) are painted. */
  painted?: number
  ends?: boolean
}>(), { painted: Infinity, ends: false })
const emit = defineEmits<{ pick: [pose: Pose] }>()
const rows = 2 * limits[1] / cell

function region(obstacle: number) {
  let path = ''
  columns.forEach((column, i) => {
    for (const { b, obstacle: o } of column.blocked) {
      if (o === obstacle && i * rows + (b + limits[1]) / cell < props.painted)
        path += `M${column.a + limits[0]} ${limits[1] - b}h${cell}v${-cell}h${-cell}z`
    }
  })
  return path
}

/** A point touched on the map is a posture of the arm. */
function pick(event: PointerEvent) {
  if (event.type === 'pointermove' && !event.buttons) return
  const map = event.currentTarget as SVGSVGElement
  const matrix = map.getScreenCTM()
  if (!matrix) return
  const point = new DOMPoint(event.clientX, event.clientY).matrixTransform(matrix.inverse())
  const clamp = (v: number, limit: number) => Math.round(Math.max(-limit, Math.min(limit, v)))
  emit('pick', [clamp(point.x - limits[0], limits[0]), clamp(limits[1] - point.y, limits[1])])
}
</script>
<template>
  <svg class="angle-map" viewBox="0 0 360 300" role="img" aria-label="横が関節1、縦が関節2の角度の地図"
    @pointerdown="pick" @pointermove="pick">
    <rect class="frame" width="360" height="300" />
    <path class="region obstacle0" :d="region(0)" />
    <path class="region obstacle1" :d="region(1)" />
    <slot />
    <template v-if="ends">
      <circle class="end start" :cx="start[0] + limits[0]" :cy="limits[1] - start[1]" r="6" />
      <circle class="end goal" :cx="goal[0] + limits[0]" :cy="limits[1] - goal[1]" r="6" />
    </template>
    <text x="354" y="292" text-anchor="end">関節1 →</text>
    <text transform="translate(18 8) rotate(-90)" text-anchor="end">関節2 →</text>
  </svg>
</template>
