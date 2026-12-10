import { ref } from 'vue'

/** Shared open state: the footer button toggles it, the sidebar reads it. */
export const slideSidebarOpen = ref(false)
