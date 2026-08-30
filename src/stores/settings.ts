import { defineStore } from 'pinia'
import { ref } from 'vue'

interface AppSettings {
  id: number
  vault_folder_path: string
  master_note_path: string | null
  semester: string | null
  year: number | null
  quiet_hours_start: string | null
  quiet_hours_end: string | null
  ollama_model: string | null
  vision_model: string | null
  nudges_enabled: boolean
  timetable_image_path: string | null
  updated_at: string
}

async function parseOrThrow(res: Response): Promise<AppSettings> {
  const body = await res.json().catch(() => ({}))
  if (!res.ok) {
    // Backend error responses are {"detail": "..."} — never a real
    // AppSettings — so never assign this into the store's state, or every
    // component reading settings.value.* silently breaks at once.
    throw new Error(body.detail || `Request failed (${res.status})`)
  }
  return body as AppSettings
}

export const useSettingsStore = defineStore('settings', () => {
  const settings = ref<AppSettings | null>(null)
  const loaded = ref(false)

  async function fetchSettings() {
    const res = await fetch('/api/settings')
    settings.value = await parseOrThrow(res)
    loaded.value = true
  }

  async function patchSettings(patch: Partial<AppSettings>) {
    const res = await fetch('/api/settings', {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(patch),
    })
    settings.value = await parseOrThrow(res)
  }

  async function uploadTimetable(file: File) {
    const form = new FormData()
    form.append('file', file)
    const res = await fetch('/api/settings/timetable', { method: 'POST', body: form })
    settings.value = await parseOrThrow(res)
  }

  return { settings, loaded, fetchSettings, patchSettings, uploadTimetable }
})
