<script setup lang="ts">
import { computed, ref } from 'vue'
import { useNav } from '@slidev/client'
import { assetUrl } from '../lib/assets'
import Video from './Video.vue'

// One solution found by planning_demo (uv run planning-demo --slides ../public/assets).
// Paths are written out so that the standalone build can embed the files.
const steps = [
  { caption: '最初の状態', image: '/assets/fridge-start.jpg', video: '' },
  { caption: '缶Bをどかす', image: '/assets/fridge-move-1.jpg', video: '/assets/fridge-move-1.mp4' },
  { caption: '缶Aをどかす', image: '/assets/fridge-move-2.jpg', video: '/assets/fridge-move-2.mp4' },
  { caption: '缶Cをどかす', image: '/assets/fridge-move-3.jpg', video: '/assets/fridge-move-3.mp4' },
  { caption: '青い缶を取り出す', image: '/assets/fridge-move-4.jpg', video: '/assets/fridge-move-4.mp4' },
]
const last = steps.length - 1

const { isPrintMode } = useNav()
const step = ref(0)
const shown = computed(() => isPrintMode.value ? last : step.value)
const current = computed(() => steps[shown.value])
</script>
<template>
  <figure class="solution-steps" @keydown.stop>
    <div class="stage">
      <Video v-if="current.video" :key="current.video" :src="current.video" type="video/mp4"
        :title="current.caption" :poster="current.image" autoplay muted />
      <img v-else :src="assetUrl(current.image)" :alt="current.caption" />
    </div>
    <figcaption>
      <output aria-live="polite">{{ shown + 1 }} / {{ steps.length }}<br />{{ current.caption }}</output>
      <div class="interactive-controls">
        <button type="button" :disabled="shown === last" @click="step++">次へ</button>
        <button type="button" @click="step = 0">リセット</button>
      </div>
    </figcaption>
  </figure>
</template>
