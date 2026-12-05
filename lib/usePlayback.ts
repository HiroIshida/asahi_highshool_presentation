import { ref, watch } from 'vue'
import { usePresentationActive } from './usePresentationActive'

/** Advances while running: tick gets the seconds since the last frame and says whether to go on. */
export function usePlayback(tick: (seconds: number) => boolean) {
  const active = usePresentationActive()
  const running = ref(false)
  watch([running, active], (_value, _old, onCleanup) => {
    if (!running.value || !active.value) { running.value = false; return }
    let before = performance.now()
    let frame = requestAnimationFrame(function step(now) {
      const seconds = Math.min(0.1, Math.max(0, now - before) / 1000)
      before = now
      if (tick(seconds)) frame = requestAnimationFrame(step)
      else running.value = false
    })
    onCleanup(() => cancelAnimationFrame(frame))
  })
  return running
}
