import { defineStore } from 'pinia'
import { useStorage } from '@vueuse/core'

export const useLayoutStore = defineStore('layout', () => {
  const sidebarCollapsed = useStorage('basecamp:sidebar-collapsed', false)

  function toggleSidebar() {
    sidebarCollapsed.value = !sidebarCollapsed.value
  }

  return { sidebarCollapsed, toggleSidebar }
})
