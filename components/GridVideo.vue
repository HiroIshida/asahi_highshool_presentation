<script setup lang="ts">
import Video from './Video.vue'

// A muted looping grid of 2 rows × 4 columns whose last cell is blank: the slot text goes there.
defineProps<{ src: string, title: string, poster?: string }>()
</script>
<template>
  <figure class="grid-video">
    <Video :src="src" type="video/mp4" :title="title" :poster="poster" autoplay muted loop />
    <figcaption><slot /></figcaption>
  </figure>
</template>
