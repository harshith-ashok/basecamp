<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useDashboardStore } from '../stores/dashboard'
import { useMatrixStore } from '../stores/matrix'
import { useHabitsStore } from '../stores/habits'
import { useDumpStore } from '../stores/dump'
import { useSubjectsStore } from '../stores/subjects'
import DashboardCard from '../components/dashboard/DashboardCard.vue'
import EmptyState from '../components/dashboard/EmptyState.vue'
import TimetableCard from '../components/dashboard/TimetableCard.vue'
import EisenhowerCard from '../components/dashboard/EisenhowerCard.vue'
import HabitsCard from '../components/dashboard/HabitsCard.vue'
import DumpCard from '../components/dashboard/DumpCard.vue'
import SubjectsCard from '../components/dashboard/SubjectsCard.vue'

interface CardDef {
  title: string
  subtitle?: string
  tagText: string
  tagType: 'info' | 'warn' | 'error' | 'ok'
  span: number
  kind: 'timetable' | 'eisenhower' | 'habits' | 'dump' | 'subjects' | 'empty'
  message?: string
}

const dashboard = useDashboardStore()
const matrix = useMatrixStore()
const habits = useHabitsStore()
const dump = useDumpStore()
const subjects = useSubjectsStore()
onMounted(() => {
  dashboard.fetchLayout()
  matrix.fetchTasks()
  habits.fetchHabits()
  dump.fetchItems()
})

const urgentCount = computed(() => matrix.tasks.filter((t) => t.quadrant === 'q1').length)
const trackedCount = computed(() => habits.habits.filter((h) => h.kind === 'time').length)
const pendingDumpCount = computed(() => dump.items.filter((i) => i.status === 'pending').length)

const CARD_DEFS = computed<Record<string, CardDef>>(() => ({
  timetable: { title: 'timetable', subtitle: '.png', tagText: 'static image', tagType: 'info', span: 7, kind: 'timetable' },
  ai_suggestion: {
    title: 'tackle_next',
    tagText: 'ai',
    tagType: 'warn',
    span: 5,
    kind: 'empty',
    message: 'No "what to work on next" suggestion feature yet — not part of any shipped phase.',
  },
  eisenhower: {
    title: 'eisenhower',
    subtitle: '.md',
    tagText: `${urgentCount.value} urgent`,
    tagType: urgentCount.value > 0 ? 'error' : 'ok',
    span: 6,
    kind: 'eisenhower',
  },
  dump: {
    title: 'dump',
    subtitle: '.inbox',
    tagText: pendingDumpCount.value ? `${pendingDumpCount.value} waiting` : 'empty',
    tagType: pendingDumpCount.value ? 'warn' : 'ok',
    span: 6,
    kind: 'dump',
  },
  habits: {
    title: 'habits',
    subtitle: '.log',
    tagText: `${trackedCount.value} tracked`,
    tagType: 'info',
    span: 7,
    kind: 'habits',
  },
  subjects: {
    title: 'subjects',
    subtitle: '.yaml',
    tagText: `${subjects.subjects.length} tags`,
    tagType: 'ok',
    span: 5,
    kind: 'subjects',
  },
}))

const visibleCards = computed(() => dashboard.layout.filter((c) => c.visible && CARD_DEFS.value[c.card_id]))

const draggingId = ref<string | null>(null)
const dragOverId = ref<string | null>(null)

function onDragStart(cardId: string) {
  draggingId.value = cardId
}
function onDragEnd() {
  draggingId.value = null
  dragOverId.value = null
}
function onDragOverCard(cardId: string) {
  if (cardId !== draggingId.value) dragOverId.value = cardId
}
function onDragLeaveCard() {
  dragOverId.value = null
}
function onDropCard(cardId: string) {
  dragOverId.value = null
  if (draggingId.value && draggingId.value !== cardId) {
    dashboard.reorder(draggingId.value, cardId)
  }
  draggingId.value = null
}
</script>

<template>
  <div class="p-5 pb-16">
    <div class="grid grid-cols-12 gap-3.5">
      <DashboardCard
        v-for="card in visibleCards"
        :key="card.card_id"
        :card-id="card.card_id"
        :title="CARD_DEFS[card.card_id].title"
        :subtitle="CARD_DEFS[card.card_id].subtitle"
        :tag-text="CARD_DEFS[card.card_id].tagText"
        :tag-type="CARD_DEFS[card.card_id].tagType"
        :span="CARD_DEFS[card.card_id].span"
        :drag-over="dragOverId === card.card_id"
        :class="draggingId === card.card_id ? 'opacity-40' : ''"
        @dragstart="onDragStart"
        @dragend="onDragEnd"
        @dragover-card="onDragOverCard"
        @dragleave-card="onDragLeaveCard"
        @drop-card="onDropCard"
      >
        <TimetableCard v-if="CARD_DEFS[card.card_id].kind === 'timetable'" />
        <EisenhowerCard v-else-if="CARD_DEFS[card.card_id].kind === 'eisenhower'" />
        <HabitsCard v-else-if="CARD_DEFS[card.card_id].kind === 'habits'" />
        <DumpCard v-else-if="CARD_DEFS[card.card_id].kind === 'dump'" />
        <SubjectsCard v-else-if="CARD_DEFS[card.card_id].kind === 'subjects'" />
        <EmptyState v-else :message="CARD_DEFS[card.card_id].message!" />
      </DashboardCard>
    </div>
  </div>
</template>
