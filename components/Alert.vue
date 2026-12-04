<script setup lang="ts">
import AcademicBlock from './AcademicBlock.vue'
defineProps<{ title?: string; label?: string }>()
</script>
<template><AcademicBlock kind="alert" :label="label || '重要'" :title="title"><slot /></AcademicBlock></template>
