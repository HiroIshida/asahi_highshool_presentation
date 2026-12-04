import { computed } from 'vue'
import { useIsSlideActive, useNav, useSlideContext } from '@slidev/client'

/** Preloaded slides, overview thumbnails and exports must never start media. */
export function usePresentationActive() {
  const active = useIsSlideActive()
  const { isPrintMode } = useNav()
  const { $renderContext } = useSlideContext()
  return computed(() => active.value && !isPrintMode.value
    && ['slide', 'presenter'].includes($renderContext.value))
}
