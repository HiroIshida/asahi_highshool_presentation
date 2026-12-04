<script setup lang="ts">
import { ref, watch } from 'vue'
import { assetUrl } from '../lib/assets'
import { usePresentationActive } from '../lib/usePresentationActive'

defineProps<{ src: string; title: string }>()
const active = usePresentationActive()
const loaded = ref(false)
watch(active, value => { if (!value) loaded.value = false })
</script>
<template>
  <figure class="external-embed">
    <iframe v-if="loaded && active" :src="assetUrl(src)" :title="title" allowfullscreen
      referrerpolicy="strict-origin-when-cross-origin" />
    <button v-else class="embed-load" type="button" @click="loaded = true">{{ title }}を表示</button>
    <figcaption><a :href="assetUrl(src)" target="_blank" rel="noopener noreferrer">{{ title }}を別タブで開く ↗</a></figcaption>
  </figure>
</template>
