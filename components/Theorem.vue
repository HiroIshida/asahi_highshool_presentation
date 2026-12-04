<script setup lang="ts">
import AcademicBlock from './AcademicBlock.vue'
defineProps<{ title?: string; label?: string }>()
</script>
<template><AcademicBlock kind="theorem" :label="label || '定理'" :title="title"><slot /></AcademicBlock></template>
