<script setup lang="ts">
import { computed } from 'vue'
const props = withDefaults(defineProps<{ ratio?: string }>(), { ratio: '1:1' })
const template = computed(() => {
  const parts = props.ratio.split(':').map(Number)
  return parts.length === 2 && parts.every(n => Number.isFinite(n) && n > 0)
    ? parts.map(n => `${n}fr`).join(' ') : '1fr 1fr'
})
</script>
<template>
  <div class="beamer-columns" :style="{ gridTemplateColumns: template }">
    <div class="beamer-column"><slot name="left" /></div>
    <div class="beamer-column"><slot name="right" /></div>
  </div>
</template>
