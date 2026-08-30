import { defineStore } from 'pinia'
import { ref } from 'vue'

export interface DumpItem {
  id: number
  content_type: 'text' | 'image' | 'pdf'
  content: string
  status: 'pending' | 'confirmed' | 'rejected'
  suggested_subject: string | null
  confirmed_subject: string | null
  vault_path: string | null
  synced: boolean
  created_at: string
}

export const useDumpStore = defineStore('dump', () => {
  const items = ref<DumpItem[]>([])
  const loaded = ref(false)
  const error = ref<string | null>(null)

  async function fetchItems() {
    error.value = null
    try {
      const res = await fetch('/api/dump')
      if (!res.ok) throw new Error(`Dump request failed (${res.status})`)
      items.value = await res.json()
      loaded.value = true
    } catch (e) {
      error.value = e instanceof Error ? e.message : String(e)
    }
  }

  async function submitText(text: string) {
    const form = new FormData()
    form.append('text', text)
    await fetch('/api/dump', { method: 'POST', body: form })
    await fetchItems()
  }

  async function submitFile(file: File) {
    const form = new FormData()
    form.append('file', file)
    await fetch('/api/dump', { method: 'POST', body: form })
    await fetchItems()
  }

  async function confirmItem(id: number, subject: string) {
    await fetch(`/api/dump/${id}/confirm`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ subject }),
    })
    await fetchItems()
  }

  async function rejectItem(id: number) {
    await fetch(`/api/dump/${id}/reject`, { method: 'POST' })
    await fetchItems()
  }

  return { items, loaded, error, fetchItems, submitText, submitFile, confirmItem, rejectItem }
})
