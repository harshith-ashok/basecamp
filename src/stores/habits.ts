import { defineStore } from 'pinia'
import { ref } from 'vue'

export interface HeatmapCell {
  date: string
  count: number
}

export interface Habit {
  id: number
  name: string
  kind: 'time' | 'goal'
  color: string
  schedule: string | null
  weekly_target: number | null
  done_today?: boolean
  streak?: number
  heatmap?: HeatmapCell[]
  this_week_count?: number
}

export const useHabitsStore = defineStore('habits', () => {
  const habits = ref<Habit[]>([])
  const loaded = ref(false)
  const error = ref<string | null>(null)

  async function fetchHabits() {
    error.value = null
    try {
      const res = await fetch('/api/habits')
      if (!res.ok) throw new Error(`Habits request failed (${res.status})`)
      habits.value = await res.json()
      loaded.value = true
    } catch (e) {
      error.value = e instanceof Error ? e.message : String(e)
    }
  }

  async function createHabit(payload: Record<string, unknown>) {
    await fetch('/api/habits', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    })
    await fetchHabits()
  }

  async function deleteHabit(id: number) {
    await fetch(`/api/habits/${id}`, { method: 'DELETE' })
    habits.value = habits.value.filter((h) => h.id !== id)
  }

  async function toggleHabit(id: number) {
    await fetch(`/api/habits/${id}/toggle`, { method: 'POST' })
    await fetchHabits()
  }

  async function incrementHabit(id: number) {
    await fetch(`/api/habits/${id}/increment`, { method: 'POST' })
    await fetchHabits()
  }

  return { habits, loaded, error, fetchHabits, createHabit, deleteHabit, toggleHabit, incrementHabit }
})
