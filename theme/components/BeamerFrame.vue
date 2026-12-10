<script setup lang="ts">
import { computed, ref, onMounted } from 'vue'
import { useNav, useSlideContext } from '@slidev/client'
import { slideSidebarOpen } from '../../lib/useSlideSidebar'

withDefaults(defineProps<{ variant?: string }>(), { variant: 'default' })
const { $slidev, $page } = useSlideContext()
const { slides, total, go, prev, next, hasPrev, hasNext } = useNav()
const fullscreenAvailable = ref(false)
onMounted(() => { fullscreenAvailable.value = document.fullscreenEnabled })

const sections = computed(() => {
  const result: { title: string; start: number; end: number }[] = []
  for (const slide of slides.value) {
    const title = slide.meta.slide.frontmatter.section as string | undefined
    const previous = result.at(-1)
    if (title && title !== previous?.title)
      result.push({ title, start: slide.no, end: slide.no })
    else if (previous)
      previous.end = slide.no
  }
  return result
})

function navigate(event: MouseEvent, action: () => void | Promise<void>) {
  // Slidev pauses shortcuts while a button has focus. After a pointer click,
  // return focus to the presentation; preserve focus for keyboard activation.
  if (event.detail > 0) (event.currentTarget as HTMLButtonElement).blur()
  void action()
}

async function toggleFullscreen() {
  try {
    if (document.fullscreenElement) await document.exitFullscreen()
    else await document.documentElement.requestFullscreen()
  }
  catch { fullscreenAvailable.value = false }
}
</script>

<template>
  <div class="slidev-layout beamer" :class="`beamer-${variant}`">
    <nav class="beamer-nav" aria-label="セクション">
      <button v-for="section in sections" :key="section.start" type="button"
        :aria-current="$page >= section.start && $page <= section.end ? 'true' : undefined"
        @click="navigate($event, () => go(section.start))">
        {{ section.title }}
      </button>
    </nav>
    <main class="beamer-content"><slot /></main>
    <div class="beamer-progress" :style="{ width: `${100 * $page / total}%` }" aria-hidden="true" />
    <footer class="beamer-footer">
      <span class="footer-title">{{ $slidev.configs.title }}</span>
      <span v-if="$slidev.configs.author">{{ $slidev.configs.author }}</span>
      <button type="button" aria-label="スライド一覧を切り替え" :aria-expanded="slideSidebarOpen" @click="navigate($event, () => { slideSidebarOpen = !slideSidebarOpen })">一覧</button>
      <button v-if="fullscreenAvailable" type="button" aria-label="全画面を切り替え" @click="navigate($event, toggleFullscreen)">全画面</button>
      <button type="button" aria-label="前のスライド" :disabled="!hasPrev" @click="navigate($event, prev)">‹</button>
      <span class="page-count" aria-live="polite">{{ $page }} / {{ total }}</span>
      <button type="button" aria-label="次のスライド" :disabled="!hasNext" @click="navigate($event, next)">›</button>
    </footer>
  </div>
</template>
