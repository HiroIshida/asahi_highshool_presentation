<script setup lang="ts">
import { cell, columns, goal, limits, start, type Pose } from '../lib/armMap'

// Coordinates match ArmConfiguration: x is joint 1, y is joint 2, one unit per degree.
const props = withDefaults(defineProps<{
  /** How many cells (column by column, from the left and from the bottom) are painted. */
  painted?: number
  ends?: boolean
  endLabels?: boolean
  /** The names of the two axes (joint 1, joint 2). */
  axisLabels?: boolean
}>(), { painted: Infinity, ends: false, endLabels: false, axisLabels: true })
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
  <svg class="angle-map" viewBox="0 0 360 300" role="img" aria-label="xが関節1の角度、yが関節2の角度を表す座標平面"
    @pointerdown="pick" @pointermove="pick">
    <rect class="frame" width="360" height="300" />
    <path class="region obstacle0" :d="region(0)" />
    <path class="region obstacle1" :d="region(1)" />
    <path class="region obstacle2" :d="region(2)" />
    <path class="coordinate-axes" :d="`M8 ${limits[1]}H352m-8 -6l8 6-8 6M${limits[0]} 292V8m-6 8l6-8 6 8`" />
    <slot />
    <template v-if="ends">
      <circle class="end start" :cx="start[0] + limits[0]" :cy="limits[1] - start[1]" r="6" />
      <circle class="end goal" :cx="goal[0] + limits[0]" :cy="limits[1] - goal[1]" r="6" />
      <template v-if="endLabels">
        <text class="endpoint-label start" :x="start[0] + limits[0]" :y="limits[1] - start[1] - 16" text-anchor="middle">スタート</text>
        <text class="endpoint-label goal" :x="goal[0] + limits[0]" :y="limits[1] - goal[1] - 16" text-anchor="middle">ゴール</text>
      </template>
    </template>
    <text v-if="axisLabels" class="coordinate-axis-label" x="354" :y="limits[1] + 24" text-anchor="end">x（関節1の角度）</text>
    <text v-if="axisLabels" class="coordinate-axis-label" :x="limits[0] + 12" y="25">y（関節2の角度）</text>
    <text :x="limits[0] - 8" :y="limits[1] + 22" text-anchor="end">0</text>
  </svg>
</template>
