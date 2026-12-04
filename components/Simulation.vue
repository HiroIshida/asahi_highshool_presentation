<script setup lang="ts">
import { computed, onUnmounted, onMounted, ref, useId, watch } from 'vue'
import { usePresentationActive } from '../lib/usePresentationActive'

const props = withDefaults(defineProps<{
  length?: number
  gravity?: number
  damping?: number
  initialAngle?: number
}>(), { length: 1, gravity: 9.81, damping: 0.12, initialAngle: 35 })
const id = useId()
const active = usePresentationActive()
const length = ref(Math.max(0.5, Math.min(2, props.length)))
const angle = ref(props.initialAngle * Math.PI / 180)
const elapsed = ref(0)
const running = ref(false)
let velocity = 0
let animation = 0
let lastTime = 0
const bob = computed(() => ({
  x: 500 + Math.sin(angle.value) * length.value * 125,
  y: 35 + Math.cos(angle.value) * length.value * 125,
}))

function pause() { running.value = false; cancelAnimationFrame(animation) }
function reset() { pause(); velocity = 0; angle.value = props.initialAngle * Math.PI / 180; elapsed.value = 0 }
function frame(now: number) {
  if (!running.value) return
  // Semi-implicit Euler, bounded substeps. No leap forward after tab suspension.
  const duration = Math.min((now - lastTime) / 1000, 0.04)
  lastTime = now
  const steps = Math.max(1, Math.ceil(duration * 240))
  const dt = duration / steps
  for (let i = 0; i < steps; i++) {
    velocity += (-props.gravity / length.value * Math.sin(angle.value) - props.damping * velocity) * dt
    angle.value += velocity * dt
  }
  elapsed.value += duration
  animation = requestAnimationFrame(frame)
}
function toggle() {
  if (running.value) return pause()
  if (!active.value) return
  running.value = true
  lastTime = performance.now()
  animation = requestAnimationFrame(frame)
}
function onVisibilityChange() { if (document.hidden) pause() }
watch(active, value => { if (!value) pause() })
watch(length, reset)
watch(() => props.length, value => { length.value = Math.max(0.5, Math.min(2, value)) })
watch(() => [props.gravity, props.damping, props.initialAngle], reset)
onMounted(() => document.addEventListener('visibilitychange', onVisibilityChange))
onUnmounted(() => { pause(); document.removeEventListener('visibilitychange', onVisibilityChange) })
</script>
<template>
  <figure class="pendulum-simulation" aria-label="減衰振り子のシミュレーション" @keydown.stop>
    <svg viewBox="0 0 1000 330" role="img" :aria-label="`振り子の角度${(angle * 180 / Math.PI).toFixed(1)}度`">
      <path class="pendulum-support" d="M440 35 H560" />
      <line class="pendulum-rod" x1="500" y1="35" :x2="bob.x" :y2="bob.y" />
      <circle class="pendulum-bob" :cx="bob.x" :cy="bob.y" r="22" />
      <text class="simulation-time" x="50" y="85">t = {{ elapsed.toFixed(1) }} s</text>
    </svg>
    <div class="interactive-controls">
      <button type="button" :aria-pressed="running" @click="toggle">{{ running ? '一時停止' : '開始' }}</button>
      <button type="button" @click="reset">リセット</button>
      <label :for="`${id}-length`">長さ <output>{{ length.toFixed(1) }} m</output></label>
      <input :id="`${id}-length`" v-model.number="length" type="range" min="0.5" max="2" step="0.1" />
    </div>
  </figure>
</template>
