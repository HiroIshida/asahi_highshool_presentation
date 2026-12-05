<script setup lang="ts">
import SlidevVideo from '@slidev/client/builtin/SlidevVideo.vue'
import { assetUrl } from '../lib/assets'

withDefaults(defineProps<{
  src: string
  title: string
  poster?: string
  type?: string
  muted?: boolean
  loop?: boolean
  autoplay?: boolean
  portrait?: boolean
}>(), { muted: false, loop: false, autoplay: false, portrait: false })
</script>
<template>
  <SlidevVideo class="media-player local-video" :class="{ portrait }" :aria-label="title" :src="assetUrl(src)"
    :poster="assetUrl(poster)" :autoplay="autoplay" :muted="muted" :loop="loop"
    autoreset="slide" controls playsinline preload="metadata">
    <source :src="assetUrl(src)" :type="type" />
    <a :href="assetUrl(src)">{{ title }}を開く</a>
  </SlidevVideo>
</template>
