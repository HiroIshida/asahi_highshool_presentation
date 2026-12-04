<script setup lang="ts">
import AcademicBlock from './AcademicBlock.vue'
defineProps<{ title?: string; label?: string }>()
</script>
<template><AcademicBlock kind="remark" :label="label || '補足'" :title="title"><slot /></AcademicBlock></template>
