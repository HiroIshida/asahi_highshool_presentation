<script setup lang="ts">
import { computed, ref, watch, useId } from 'vue'

const props = withDefaults(defineProps<{
  kind?: 'sine' | 'cosine'
  amplitude?: number
  frequency?: number
  title?: string
}>(), { kind: 'sine', amplitude: 1, frequency: 1, title: '波形とパラメータ' })
const id = useId()
const amplitude = ref(props.amplitude)
const frequency = ref(props.frequency)
watch(() => [props.amplitude, props.frequency], () => {
  amplitude.value = props.amplitude
  frequency.value = props.frequency
})
const path = computed(() => {
  const fn = props.kind === 'cosine' ? Math.cos : Math.sin
  return Array.from({ length: 401 }, (_, i) => {
    const x = -2 * Math.PI + i * Math.PI / 100
    const y = amplitude.value * fn(frequency.value * x)
    return `${i === 0 ? 'M' : 'L'}${60 + i * 2.2},${160 - y * 60}`
  }).join(' ')
})
</script>
<template>
  <figure class="interactive-plot" :aria-label="title" @keydown.stop>
    <svg viewBox="0 0 1000 340" role="img" :aria-label="`${title}：振幅${amplitude}、周波数${frequency}`">
      <g class="plot-grid"><path v-for="y in [40, 100, 160, 220, 280]" :key="y" :d="`M60 ${y} H940`" /></g>
      <g class="plot-axis"><path d="M60 160 H950 M500 20 V290" /></g>
      <g class="plot-ticks"><text x="60" y="325">−2π</text><text x="280" y="325">−π</text><text x="500" y="325">0</text><text x="720" y="325">π</text><text x="940" y="325">2π</text><text x="28" y="50">2</text><text x="22" y="290">−2</text></g>
      <path class="plot-curve" :d="path" fill="none" />
    </svg>
    <div class="interactive-controls">
      <label :for="`${id}-amplitude`">振幅 <output>{{ amplitude.toFixed(1) }}</output></label>
      <input :id="`${id}-amplitude`" v-model.number="amplitude" type="range" min="0" max="2" step="0.1" />
      <label :for="`${id}-frequency`">周波数 <output>{{ frequency.toFixed(1) }}</output></label>
      <input :id="`${id}-frequency`" v-model.number="frequency" type="range" min="0.5" max="3" step="0.1" />
    </div>
  </figure>
</template>
