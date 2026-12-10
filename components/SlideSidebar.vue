<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useNav } from '@slidev/client'
import SlideContainer from '@slidev/client/internals/SlideContainer.vue'
import SlideWrapper from '@slidev/client/internals/SlideWrapper.vue'
import { createFixedClicks } from '@slidev/client/composables/useClicks.ts'
import { CLICKS_MAX } from '@slidev/client/constants.ts'
import { slideSidebarOpen as open } from '../lib/useSlideSidebar'

const { slides, currentSlideNo, go } = useNav()
const list = ref<HTMLElement>()
const visible = ref(new Set<number>())
let observer: IntersectionObserver | undefined

// Thumbnails are rendered only once scrolled near the viewport.
function observe(el: Element | null) {
  if (el && observer) observer.observe(el)
}

function scrollToCurrent() {
  list.value?.querySelector('[aria-current="true"]')?.scrollIntoView({ block: 'center' })
}

function onKey(event: KeyboardEvent) {
  if (event.key === 'Escape' && open.value) open.value = false
}

onMounted(() => {
  observer = new IntersectionObserver((entries) => {
    for (const entry of entries) {
      if (entry.isIntersecting) visible.value = new Set(visible.value).add(Number((entry.target as HTMLElement).dataset.no))
    }
  }, { root: list.value, rootMargin: '400px 0px' })
  window.addEventListener('keydown', onKey)
})
onBeforeUnmount(() => {
  observer?.disconnect()
  window.removeEventListener('keydown', onKey)
})
watch(open, async (value) => {
  if (!value) return
  await nextTick()
  list.value?.querySelectorAll('[data-no]').forEach(observe)
  scrollToCurrent()
})
</script>

<template>
  <Teleport to="body">
    <aside v-show="open" class="slide-sidebar" aria-label="スライド一覧">
      <header>
        <span>スライド一覧</span>
        <button type="button" aria-label="スライド一覧を閉じる" @click="open = false">×</button>
      </header>
      <ol ref="list">
        <li v-for="route in slides" :key="route.no" :data-no="route.no"
          :aria-current="route.no === currentSlideNo ? 'true' : undefined">
          <button type="button" :aria-label="`${route.no}ページへ移動`" @click="go(route.no)">
            <span class="no">{{ route.no }}</span>
            <span class="thumb">
              <SlideContainer v-if="visible.has(route.no)" :no="route.no" :width="216" class="pointer-events-none">
                <SlideWrapper :clicks-context="createFixedClicks(route, CLICKS_MAX)" :route="route" render-context="overview" />
              </SlideContainer>
            </span>
          </button>
        </li>
      </ol>
    </aside>
  </Teleport>
</template>
