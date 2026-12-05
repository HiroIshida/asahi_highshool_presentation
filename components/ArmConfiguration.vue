<script setup lang="ts">
import { computed, ref, useId, watch } from 'vue'

const props = withDefaults(defineProps<{ theta1?: number; theta2?: number }>(), { theta1: 45, theta2: -90 })
const id = useId()
const theta1 = ref(props.theta1)
const theta2 = ref(props.theta2)
watch(() => [props.theta1, props.theta2], () => {
  theta1.value = props.theta1
  theta2.value = props.theta2
})
const arm = computed(() => {
  const a = theta1.value * Math.PI / 180
  const b = a + theta2.value * Math.PI / 180
  const elbow = { x: 270 + Math.cos(a) * 110, y: 215 - Math.sin(a) * 110 }
  return { elbow, hand: { x: elbow.x + Math.cos(b) * 90, y: elbow.y - Math.sin(b) * 90 } }
})
const point = computed(() => ({ x: 940 + theta1.value, y: 215 - theta2.value }))
</script>
<template>
  <figure class="arm-configuration" aria-label="腕の姿勢と座標上の点" @keydown.stop>
    <svg viewBox="0 -20 1300 430" role="img" :aria-label="`関節1は${theta1}度、関節2は${theta2}度`">
      <path class="arm-base" d="M200 215 H340" />
      <path class="arm-link" :d="`M270 215 L${arm.elbow.x} ${arm.elbow.y} L${arm.hand.x} ${arm.hand.y}`" />
      <circle class="arm-joint" cx="270" cy="215" r="14" />
      <circle class="arm-joint" :cx="arm.elbow.x" :cy="arm.elbow.y" r="14" />
      <rect class="space-frame" x="760" y="35" width="360" height="360" />
      <path class="space-axis" d="M760 215 H1120 M940 35 V395" />
      <circle class="space-point" :cx="point.x" :cy="point.y" r="18" />
      <text x="1140" y="227">関節1</text>
      <text x="940" y="24" text-anchor="middle">関節2</text>
    </svg>
    <div class="interactive-controls">
      <label :for="`${id}-1`">関節1 <output>{{ theta1 }}°</output></label>
      <input :id="`${id}-1`" v-model.number="theta1" type="range" min="-180" max="180" step="5" />
      <label :for="`${id}-2`">関節2 <output>{{ theta2 }}°</output></label>
      <input :id="`${id}-2`" v-model.number="theta2" type="range" min="-150" max="150" step="5" />
    </div>
  </figure>
</template>
