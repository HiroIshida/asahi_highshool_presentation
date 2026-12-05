<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import SlidevVideo from '@slidev/client/builtin/SlidevVideo.vue'
import { assetUrl } from '../lib/assets'
import { usePresentationActive } from '../lib/usePresentationActive'

const props = withDefaults(defineProps<{
  src: string
  title: string
  poster?: string
  type?: string
  muted?: boolean
  loop?: boolean
  autoplay?: boolean
  portrait?: boolean
}>(), { muted: false, loop: false, autoplay: false, portrait: false })

// A video on another site is only fetched once clicked, and is dropped when the page is left.
const external = computed(() => /^https?:\/\//.test(props.src))
const active = usePresentationActive()
const playing = ref(false)
watch(active, value => { if (!value) playing.value = false })
</script>
<template>
  <figure v-if="external" class="media-player external-video" :aria-label="title">
    <video v-if="playing && active" :src="src" :muted="muted" :loop="loop" controls autoplay playsinline />
    <button v-else class="video-poster" type="button" :aria-label="`動画を再生：${title}`" @click="playing = true">
      <img v-if="poster" :src="assetUrl(poster)" :alt="title" width="1280" height="720" />
      <span v-else class="poster-title">{{ title }}</span>
      <span class="play-icon" aria-hidden="true">▶</span>
    </button>
  </figure>
  <SlidevVideo v-else class="media-player local-video" :class="{ portrait }" :aria-label="title" :src="assetUrl(src)"
    :poster="assetUrl(poster)" :autoplay="autoplay" :muted="muted" :loop="loop"
    autoreset="slide" controls playsinline preload="metadata">
    <source :src="assetUrl(src)" :type="type" />
    <a :href="assetUrl(src)">{{ title }}を開く</a>
  </SlidevVideo>
</template>
