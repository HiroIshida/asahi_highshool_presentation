<script setup lang="ts">
import AcademicBlock from './AcademicBlock.vue'
defineProps<{ title?: string; label?: string }>()
</script>
<template><AcademicBlock kind="definition" :label="label || '定義'" :title="title"><slot /></AcademicBlock></template>
