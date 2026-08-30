import { defineStore } from 'pinia'
import { ref } from 'vue'

export interface Subject {
  id: number
  name: string
  color: string
}

const FALLBACK_COLOR = '#6F6C60' // text-dim — used when a tag has no assigned subject yet

export const useSubjectsStore = defineStore('subjects', () => {
  const subjects = ref<Subject[]>([])
  const loaded = ref(false)

  async function fetchSubjects() {
    const res = await fetch('/api/subjects')
    if (!res.ok) return
    subjects.value = await res.json()
    loaded.value = true
  }

  async function createSubject(name: string, color: string) {
    const res = await fetch('/api/subjects', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, color }),
    })
    if (res.ok) subjects.value.push(await res.json())
  }

  async function updateColor(id: number, color: string) {
    const subject = subjects.value.find((s) => s.id === id)
    if (subject) subject.color = color // optimistic — reactive everywhere immediately
    await fetch(`/api/subjects/${id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ color }),
    })
  }

  async function removeSubject(id: number) {
    subjects.value = subjects.value.filter((s) => s.id !== id)
    await fetch(`/api/subjects/${id}`, { method: 'DELETE' })
  }

  /** Auto-creates a Subject for every real frontmatter tag found in the
   * vault that doesn't have one yet (backend excludes `year-3`/`uni`).
   * Returns the sync summary so the UI can report what happened. */
  async function syncFromTags(): Promise<{ created: Subject[]; skipped_tags: string[]; already_existed: number }> {
    const res = await fetch('/api/subjects/sync-from-tags', { method: 'POST' })
    const body = await res.json().catch(() => ({}))
    if (!res.ok) throw new Error(body.detail || `Sync failed (${res.status})`)
    if (Array.isArray(body.created) && body.created.length) subjects.value.push(...body.created)
    return body
  }

  /** Case-insensitive lookup; falls back to a neutral color for tags with
   * no assigned subject yet — never fabricates a color. */
  function colorFor(name: string): string {
    const match = subjects.value.find((s) => s.name.toLowerCase() === name.toLowerCase())
    return match?.color ?? FALLBACK_COLOR
  }

  function hasColor(name: string): boolean {
    return subjects.value.some((s) => s.name.toLowerCase() === name.toLowerCase())
  }

  return { subjects, loaded, fetchSubjects, createSubject, updateColor, removeSubject, syncFromTags, colorFor, hasColor }
})
