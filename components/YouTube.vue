<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { assetUrl } from '../lib/assets'
import { usePresentationActive } from '../lib/usePresentationActive'

const props = withDefaults(defineProps<{
  id: string
  title: string
  poster?: string
  alt?: string
  start?: number
  end?: number
}>(), { start: 0 })
const active = usePresentationActive()
const playing = ref(false)
const source = computed(() => {
  const params = new URLSearchParams({ autoplay: '1', rel: '0', playsinline: '1', start: String(props.start) })
  if (props.end) params.set('end', String(props.end))
  return `https://www.youtube.com/embed/${encodeURIComponent(props.id)}?${params}`
})
watch(active, value => { if (!value) playing.value = false })
</script>
<template>
  <figure class="media-player youtube-player" :aria-label="title">
    <iframe v-if="playing && active" :src="source" :title="title" allowfullscreen
      allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
      referrerpolicy="strict-origin-when-cross-origin" />
    <button v-else class="video-poster" type="button" :aria-label="`動画を再生：${title}`" @click="playing = true">
      <img v-if="poster" :src="assetUrl(poster)" :alt="alt || title" width="1280" height="720" />
      <span v-else class="poster-title">{{ title }}</span>
      <span class="play-icon" aria-hidden="true">▶</span>
    </button>
  </figure>
</template>
