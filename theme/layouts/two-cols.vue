<script setup lang="ts">
import BeamerFrame from '../components/BeamerFrame.vue'
</script>
<template>
  <BeamerFrame>
    <slot name="title" />
    <div class="beamer-columns" style="grid-template-columns: 1fr 1fr">
      <div class="beamer-column"><slot /></div>
      <div class="beamer-column"><slot name="right" /></div>
    </div>
  </BeamerFrame>
</template>
