import { defineStore } from 'pinia'
import { ref } from 'vue'

export interface MatrixTask {
  path: string
  title: string
  due: string | null
  weight: number
  tags: string[]
  quadrant: string
  position: number
  overridden: boolean
}

interface OverridePayload {
  task_ref: string
  quadrant: string
  position: number
}

export const useMatrixStore = defineStore('matrix', () => {
  const tasks = ref<MatrixTask[]>([])
  const loaded = ref(false)
  const error = ref<string | null>(null)

  async function fetchTasks() {
    error.value = null
    try {
      const res = await fetch('/api/matrix/tasks')
      if (!res.ok) throw new Error(`Matrix request failed (${res.status})`)
      tasks.value = await res.json()
      loaded.value = true
    } catch (e) {
      error.value = e instanceof Error ? e.message : String(e)
    }
  }

  async function persistOverrides(overrides: OverridePayload[]) {
    await fetch('/api/matrix/overrides', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(overrides),
    })
  }

  /** Moves `path` into `toQuadrant`, positioned just before `beforePath`
   * (or appended, if null), then persists explicit position overrides for
   * every task in the affected quadrant(s) so re-sync won't fight it. */
  function moveTask(path: string, toQuadrant: string, beforePath: string | null) {
    const task = tasks.value.find((t) => t.path === path)
    if (!task) return
    const fromQuadrant = task.quadrant

    tasks.value = tasks.value.filter((t) => t.path !== path)
    let insertAt = tasks.value.length
    if (beforePath) {
      const idx = tasks.value.findIndex((t) => t.path === beforePath)
      if (idx !== -1) insertAt = idx
    } else {
      const lastOfDest = [...tasks.value].reverse().findIndex((t) => t.quadrant === toQuadrant)
      if (lastOfDest !== -1) insertAt = tasks.value.length - lastOfDest
    }
    task.quadrant = toQuadrant
    tasks.value.splice(insertAt, 0, task)

    const affected = new Set([fromQuadrant, toQuadrant])
    const byQuadrant = new Map<string, MatrixTask[]>()
    for (const t of tasks.value) {
      if (!affected.has(t.quadrant)) continue
      if (!byQuadrant.has(t.quadrant)) byQuadrant.set(t.quadrant, [])
      byQuadrant.get(t.quadrant)!.push(t)
    }

    const payload: OverridePayload[] = []
    for (const list of byQuadrant.values()) {
      list.forEach((t, i) => {
        t.position = i
        t.overridden = true
        payload.push({ task_ref: t.path, quadrant: t.quadrant, position: i })
      })
    }
    persistOverrides(payload)
  }

  return { tasks, loaded, error, fetchTasks, moveTask }
})
