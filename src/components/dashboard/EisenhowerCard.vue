<script setup lang="ts">
import { onMounted } from 'vue'
import { useMatrixStore } from '../../stores/matrix'

const matrix = useMatrixStore()
onMounted(() => matrix.fetchTasks())

const QUADRANTS = [
  { id: 'q1', label: 'Cram zone', bg: 'bg-error-bg', heading: 'text-error' },
  { id: 'q2', label: 'Study plan', bg: 'bg-info-bg', heading: 'text-info' },
  { id: 'q3', label: 'Quick admin', bg: 'bg-warn-bg', heading: 'text-warn' },
  { id: 'q4', label: 'Skip / delegate', bg: 'bg-bg-well', heading: 'text-text-dim' },
]

function tasksFor(id: string) {
  return matrix.tasks.filter((t) => t.quadrant === id).slice(0, 2)
}
</script>

<template>
  <div v-if="matrix.tasks.length === 0" class="h-full min-h-[80px] flex items-center justify-center text-text-faint text-[11px] text-center px-2">
    No tasks yet — tag a note with <code class="bg-bg-well px-1 rounded">due:</code> frontmatter.
  </div>
  <div v-else class="grid grid-cols-2 grid-rows-2 gap-2 h-[190px]">
    <div v-for="q in QUADRANTS" :key="q.id" class="rounded p-1.5 overflow-hidden" :class="q.bg">
      <h4 class="text-[10.5px] uppercase tracking-wide font-semibold m-0 mb-1" :class="q.heading">{{ q.label }}</h4>
      <ul class="list-none m-0 p-0 text-[11.5px] space-y-0.5">
        <li v-for="t in tasksFor(q.id)" :key="t.path" class="truncate text-text">{{ t.title }}</li>
        <li v-if="tasksFor(q.id).length === 0" class="text-text-faint">—</li>
      </ul>
    </div>
  </div>
</template>
