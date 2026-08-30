<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { formatDistanceToNow } from 'date-fns'
import { Copy, Check, Bell } from '@lucide/vue'
import { useMatrixStore } from '../stores/matrix'
import { useNotificationsStore } from '../stores/notifications'

const matrix = useMatrixStore()
const notifications = useNotificationsStore()

const feedUrl = `${window.location.origin}/api/calendar.ics`
const status = ref<{ generated_at: string | null; event_count: number }>({ generated_at: null, event_count: 0 })
const copied = ref(false)

onMounted(async () => {
  matrix.fetchTasks()
  const res = await fetch('/api/calendar/status')
  status.value = await res.json()
})

async function copyFeedUrl() {
  await navigator.clipboard.writeText(feedUrl)
  copied.value = true
  setTimeout(() => (copied.value = false), 1200)
}

const upcoming = computed(() =>
  matrix.tasks
    .filter((t) => t.due)
    .sort((a, b) => (a.due! < b.due! ? -1 : 1))
    .slice(0, 6),
)

const today = new Date()
const monthLabel = today.toLocaleDateString(undefined, { month: 'long', year: 'numeric' })
const daysInMonth = new Date(today.getFullYear(), today.getMonth() + 1, 0).getDate()
const firstDow = new Date(today.getFullYear(), today.getMonth(), 1).getDay()

const eventDaysOfMonth = computed(() => {
  const set = new Set<number>()
  for (const t of matrix.tasks) {
    if (!t.due) continue
    const d = new Date(t.due)
    if (d.getFullYear() === today.getFullYear() && d.getMonth() === today.getMonth()) {
      set.add(d.getDate())
    }
  }
  return set
})

function dueLabel(due: string): string {
  return formatDistanceToNow(new Date(due), { addSuffix: true })
}
</script>

<template>
  <div class="p-5 grid grid-cols-[1.4fr_1fr] gap-4.5 items-start">
    <div class="col-span-2">
      <h1 class="text-[15px] font-semibold m-0 mb-0.5">Calendar</h1>
      <span class="text-text-faint text-[11.5px]">
        subscribe once in Google Calendar — every deadline the AI pulls from your vault shows up automatically
      </span>
    </div>

    <div>
      <div class="bg-bg-card border border-border rounded p-3.5 mb-4">
        <h3 class="text-xs m-0 mb-2">subscribable feed</h3>
        <div class="flex gap-2">
          <input readonly :value="feedUrl" class="flex-1 bg-bg-well border border-border rounded px-2.5 py-1.5 text-text-dim text-xs" />
          <button class="bg-text text-bg-card rounded px-3.5 flex items-center gap-1.5 text-xs font-semibold" @click="copyFeedUrl">
            <Check v-if="copied" :size="12" />
            <Copy v-else :size="12" />
            {{ copied ? 'Copied' : 'Copy' }}
          </button>
        </div>
        <div class="text-[10.5px] text-text-faint mt-2">
          Google Calendar → Other calendars → From URL → paste this. Refreshes automatically every 5 minutes.
        </div>
        <div class="flex items-center gap-1.5 mt-2.5 text-[11px] text-ok">
          <span class="w-1.5 h-1.5 rounded-full bg-ok" />
          <template v-if="status.generated_at">
            last synced {{ formatDistanceToNow(new Date(status.generated_at), { addSuffix: true }) }} · {{ status.event_count }} events
          </template>
          <template v-else>not synced yet</template>
        </div>
      </div>

      <div class="bg-bg-card border border-border rounded p-3.5 mb-4">
        <h3 class="text-xs m-0 mb-2 flex items-center gap-1.5"><Bell :size="12" /> notifications</h3>
        <div v-if="notifications.permission === 'granted'" class="text-[11px] text-ok mb-2">Browser notifications enabled.</div>
        <button
          v-else
          class="text-[11px] text-info border border-info rounded px-2.5 py-1 hover:bg-info-bg mb-2"
          @click="notifications.enable"
        >
          Enable browser notifications
        </button>
        <div v-if="notifications.error" class="text-error text-[11px] mb-2">{{ notifications.error }}</div>
        <div>
          <button class="text-[11px] text-text-dim border border-border rounded px-2.5 py-1 hover:bg-bg-well" @click="notifications.sendTest">
            Send test nudge
          </button>
        </div>
        <div v-if="notifications.testResult" class="text-[10.5px] text-text-faint mt-2">{{ notifications.testResult }}</div>
      </div>

      <div>
        <h3 class="text-xs m-0 mb-2">upcoming — synced</h3>
        <div v-if="upcoming.length === 0" class="text-text-faint text-[11px]">No upcoming deadlines.</div>
        <div v-for="t in upcoming" :key="t.path" class="flex items-center gap-2 py-1.5 border-b border-border last:border-b-0 text-[11.5px]">
          <span class="w-0.75 h-6 rounded-sm bg-info shrink-0" />
          <span class="flex-1 truncate">{{ t.title }}</span>
          <span class="text-text-faint text-[10.5px]">{{ dueLabel(t.due!) }}</span>
        </div>
      </div>
    </div>

    <div class="bg-bg-card border border-border rounded p-3.5">
      <div class="flex justify-between items-center mb-2.5">
        <h3 class="text-xs m-0">{{ monthLabel }}</h3>
      </div>
      <div class="grid grid-cols-7 gap-1">
        <div v-for="d in ['S', 'M', 'T', 'W', 'T', 'F', 'S']" :key="d" class="text-center text-[9.5px] text-text-faint pb-1">{{ d }}</div>
        <div v-for="n in firstDow" :key="`empty-${n}`" />
        <div
          v-for="d in daysInMonth"
          :key="d"
          class="aspect-square rounded border text-[10.5px] p-1 relative"
          :class="d === today.getDate() ? 'border-info bg-info-bg text-info font-semibold' : 'border-border text-text-dim'"
        >
          {{ d }}
          <div v-if="eventDaysOfMonth.has(d)" class="absolute bottom-1 left-1 w-1 h-1 rounded-full bg-info" />
        </div>
      </div>
    </div>
  </div>
</template>
