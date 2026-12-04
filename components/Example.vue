<script setup lang="ts">
import AcademicBlock from './AcademicBlock.vue'
defineProps<{ title?: string; label?: string }>()
</script>
<template><AcademicBlock kind="example" :label="label || '具体例'" :title="title"><slot /></AcademicBlock></template>
