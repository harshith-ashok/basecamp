import { defineStore } from 'pinia'
import { ref } from 'vue'

export interface LayoutCard {
  card_id: string
  position: number
  visible: boolean
}

export const useDashboardStore = defineStore('dashboard', () => {
  const layout = ref<LayoutCard[]>([])
  const loaded = ref(false)

  async function fetchLayout() {
    const res = await fetch('/api/dashboard/layout')
    layout.value = (await res.json()).sort((a: LayoutCard, b: LayoutCard) => a.position - b.position)
    loaded.value = true
  }

  async function saveLayout() {
    const ordered = layout.value.map((card, i) => ({ ...card, position: i }))
    layout.value = ordered
    await fetch('/api/dashboard/layout', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(ordered),
    })
  }

  function reorder(cardId: string, targetId: string) {
    const from = layout.value.findIndex((c) => c.card_id === cardId)
    const to = layout.value.findIndex((c) => c.card_id === targetId)
    if (from === -1 || to === -1 || from === to) return
    const [moved] = layout.value.splice(from, 1)
    layout.value.splice(to, 0, moved)
    saveLayout()
  }

  return { layout, loaded, fetchLayout, saveLayout, reorder }
})
