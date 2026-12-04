<script setup lang="ts">
defineProps<{ kind: string; label: string; title?: string }>()
</script>
<template>
  <section class="academic-block" :data-kind="kind" :aria-label="title ? `${label}：${title}` : label">
    <header>{{ label }}<template v-if="title">：{{ title }}</template></header>
    <div class="block-body"><slot /><span v-if="kind === 'proof'" class="qed" aria-label="証明終">□</span></div>
  </section>
</template>
