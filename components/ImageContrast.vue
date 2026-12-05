<script setup lang="ts">
import { assetUrl } from '../lib/assets'

defineProps<{ left: string; leftAlt: string; leftCaption: string; right: string; rightAlt: string; rightCaption: string }>()
</script>
<template>
  <div class="image-contrast">
    <div class="contrast-message"><slot /></div>
    <figure>
      <img :src="assetUrl(left)" :alt="leftAlt" />
      <figcaption>{{ leftCaption }}</figcaption>
    </figure>
    <figure>
      <img :src="assetUrl(right)" :alt="rightAlt" />
      <figcaption>{{ rightCaption }}</figcaption>
    </figure>
  </div>
</template>
