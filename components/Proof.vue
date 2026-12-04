<script setup lang="ts">
import AcademicBlock from './AcademicBlock.vue'
defineProps<{ title?: string; label?: string }>()
</script>
<template><AcademicBlock kind="proof" :label="label || '証明'" :title="title"><slot /></AcademicBlock></template>
