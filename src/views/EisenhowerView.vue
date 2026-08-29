<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { formatDistanceToNow, isPast } from 'date-fns'
import { useMatrixStore, type MatrixTask } from '../stores/matrix'
import { useSubjectsStore } from '../stores/subjects'

const matrix = useMatrixStore()
const subjects = useSubjectsStore()
onMounted(() => matrix.fetchTasks())

interface QuadrantDef {
  id: string
  title: string
  desc: string
  bg: string
  heading: string
  descColor: string
}

const QUADRANTS: QuadrantDef[] = [
  { id: 'q1', title: 'Cram zone', desc: 'urgent + important — do this first', bg: 'bg-error-bg', heading: 'text-error', descColor: 'text-error/80' },
  { id: 'q2', title: 'Study plan', desc: 'important, not urgent — schedule it', bg: 'bg-info-bg', heading: 'text-info', descColor: 'text-info/80' },
  { id: 'q3', title: 'Quick admin', desc: 'urgent, not important — batch it', bg: 'bg-warn-bg', heading: 'text-warn', descColor: 'text-warn/80' },
  { id: 'q4', title: 'Skip / delegate', desc: 'neither — clear the noise', bg: 'bg-bg-well', heading: 'text-text-dim', descColor: 'text-text-faint' },
]

function tasksFor(quadrantId: string): MatrixTask[] {
  return matrix.tasks.filter((t) => t.quadrant === quadrantId)
}

function dueLabel(task: MatrixTask): string {
  if (!task.due) return `weight ${task.weight}/10`
  const d = new Date(task.due)
  const overdue = isPast(d) && !isToday(d)
  return `${overdue ? 'overdue' : 'due'} ${formatDistanceToNow(d, { addSuffix: true })}`
}
function isToday(d: Date): boolean {
  const now = new Date()
  return d.toDateString() === now.toDateString()
}

const draggingPath = ref<string | null>(null)
const dragOverPath = ref<string | null>(null)

function onDragStart(path: string) {
  draggingPath.value = path
}
function onDragEnd() {
  draggingPath.value = null
  dragOverPath.value = null
}
function onDropOnTask(quadrantId: string, beforePath: string) {
  if (draggingPath.value) matrix.moveTask(draggingPath.value, quadrantId, beforePath)
  draggingPath.value = null
  dragOverPath.value = null
}
function onDropOnQuadrant(quadrantId: string) {
  if (draggingPath.value) matrix.moveTask(draggingPath.value, quadrantId, null)
  draggingPath.value = null
  dragOverPath.value = null
}

const hasError = computed(() => matrix.error !== null)
</script>

<template>
  <div class="p-5 flex-1 min-h-0 flex flex-col">
    <div class="flex items-baseline gap-2.5 mb-4">
      <h1 class="text-[15px] font-semibold m-0">Eisenhower Matrix</h1>
      <span class="text-text-faint text-[11.5px]">tasks pulled from vault tags + due dates · drag between quadrants to override</span>
    </div>

    <div v-if="hasError" class="text-error text-xs mb-3">Vault unreachable: {{ matrix.error }}</div>
    <div v-else-if="!matrix.loaded" class="text-text-faint text-xs mb-3">loading tasks…</div>
    <div v-else-if="matrix.tasks.length === 0" class="text-text-faint text-xs mb-3">
      No tasks found — tag a note with <code class="bg-bg-well px-1 rounded">due: YYYY-MM-DD</code> frontmatter to see it here.
    </div>

    <div class="grid grid-cols-2 grid-rows-2 gap-3.5 flex-1 min-h-[520px]">
      <div v-for="q in QUADRANTS" :key="q.id" class="rounded border border-border p-3.5 overflow-y-auto flex flex-col" :class="q.bg">
        <h2 class="text-xs uppercase tracking-wide m-0 mb-0.5 font-semibold" :class="q.heading">{{ q.title }}</h2>
        <div class="text-[10.5px] mb-2.5" :class="q.descColor">{{ q.desc }}</div>
        <ul class="list-none m-0 p-0 flex-1" @dragover.prevent @drop.prevent="onDropOnQuadrant(q.id)">
          <li
            v-for="task in tasksFor(q.id)"
            :key="task.path"
            class="bg-bg-card border border-border border-l-[3px] rounded px-2.5 py-1.5 mb-1.5 cursor-grab active:cursor-grabbing"
            :class="draggingPath === task.path ? 'opacity-40' : ''"
            :style="{ borderLeftColor: task.tags.length ? subjects.colorFor(task.tags[0]) : 'var(--color-border-strong)' }"
            draggable="true"
            @dragstart="onDragStart(task.path)"
            @dragend="onDragEnd"
            @dragover.prevent.stop
            @drop.prevent.stop="onDropOnTask(q.id, task.path)"
          >
            <div class="text-xs">{{ task.title }}</div>
            <div class="flex justify-between mt-1 text-[10px] text-text-faint">
              <span v-if="task.tags.length" class="font-semibold" :style="{ color: subjects.colorFor(task.tags[0]) }">#{{ task.tags[0] }}</span>
              <span>{{ dueLabel(task) }}</span>
            </div>
          </li>
        </ul>
      </div>
    </div>
  </div>
</template>
