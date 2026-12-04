<script setup lang="ts">
import AcademicBlock from './AcademicBlock.vue'
defineProps<{ title?: string; label?: string }>()
</script>
<template><AcademicBlock kind="lemma" :label="label || '補題'" :title="title"><slot /></AcademicBlock></template>
