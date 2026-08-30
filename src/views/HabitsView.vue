<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { Plus, Trash2 } from '@lucide/vue'
import { useHabitsStore } from '../stores/habits'

const habits = useHabitsStore()
onMounted(() => habits.fetchHabits())

const timeHabits = computed(() => habits.habits.filter((h) => h.kind === 'time'))
const goalHabits = computed(() => habits.habits.filter((h) => h.kind === 'goal'))

const dayBlocks = computed(() => {
  const nowHour = new Date().getHours()
  const blocks = []
  for (let h = 0; h < 24; h += 2) {
    blocks.push({ hour: h, past: h < nowHour, now: h <= nowHour && nowHour < h + 2 })
  }
  return blocks
})

function formatTime12h(hhmm: string | null): string {
  if (!hhmm) return ''
  const [h, m] = hhmm.split(':').map(Number)
  const period = h >= 12 ? 'PM' : 'AM'
  const h12 = h % 12 === 0 ? 12 : h % 12
  return `${h12}:${String(m).padStart(2, '0')} ${period}`
}

function heatColor(count: number): string {
  if (count <= 0) return 'var(--color-bg-well)'
  if (count === 1) return '#CFE3D5'
  if (count === 2) return '#8FC2A0'
  return 'var(--color-ok)'
}

// --- add habit form ---
const showAddForm = ref(false)
const newName = ref('')
const newKind = ref<'time' | 'goal'>('time')
const newTime = ref('06:00')
const newTarget = ref(3)

async function submitAdd() {
  if (!newName.value.trim()) return
  await habits.createHabit({
    name: newName.value.trim(),
    kind: newKind.value,
    schedule: newKind.value === 'time' ? newTime.value : undefined,
    weekly_target: newKind.value === 'goal' ? newTarget.value : undefined,
  })
  newName.value = ''
  showAddForm.value = false
}
</script>

<template>
  <div class="p-5 flex-1 overflow-y-auto">
    <div class="mb-4">
      <div class="flex items-center gap-2.5">
        <h1 class="text-[15px] font-semibold m-0">Habits</h1>
        <button
          class="ml-auto flex items-center gap-1 text-[11px] text-info border border-info rounded px-2 py-1 hover:bg-info-bg"
          @click="showAddForm = !showAddForm"
        >
          <Plus :size="12" /> Add habit
        </button>
      </div>
      <span class="text-text-faint text-[11.5px]">time-based habits track against the clock — goal-based habits track against a weekly target</span>
    </div>

    <div v-if="showAddForm" class="bg-bg-card border border-border rounded p-3.5 mb-4 flex items-end gap-2.5 flex-wrap">
      <div class="flex flex-col gap-1">
        <label class="text-[10px] text-text-faint">name</label>
        <input v-model="newName" type="text" class="bg-bg-well border border-border rounded px-2 py-1 text-xs w-40" placeholder="Gym" />
      </div>
      <div class="flex flex-col gap-1">
        <label class="text-[10px] text-text-faint">kind</label>
        <select v-model="newKind" class="bg-bg-well border border-border rounded px-2 py-1 text-xs">
          <option value="time">time-based</option>
          <option value="goal">goal-based</option>
        </select>
      </div>
      <div v-if="newKind === 'time'" class="flex flex-col gap-1">
        <label class="text-[10px] text-text-faint">time</label>
        <input v-model="newTime" type="time" class="bg-bg-well border border-border rounded px-2 py-1 text-xs" />
      </div>
      <div v-else class="flex flex-col gap-1">
        <label class="text-[10px] text-text-faint">weekly target</label>
        <input v-model.number="newTarget" type="number" min="1" class="bg-bg-well border border-border rounded px-2 py-1 text-xs w-16" />
      </div>
      <button class="bg-text text-bg-card rounded px-3 py-1.5 text-xs font-semibold" @click="submitAdd">+ Add</button>
    </div>

    <div v-if="habits.error" class="text-error text-xs mb-3">Vault unreachable: {{ habits.error }}</div>

    <div class="bg-bg-card border border-border rounded p-4 mb-4">
      <h2 class="text-xs uppercase tracking-wide text-text-dim m-0 mb-3">time-based — today</h2>
      <div class="flex gap-1 mb-1.5">
        <div v-for="b in dayBlocks" :key="b.hour" class="flex-1 flex flex-col gap-0.5 items-center">
          <div
            class="w-full h-[26px] rounded-sm border border-border"
            :class="b.now ? 'outline outline-2 outline-info -outline-offset-2' : ''"
            :style="{ background: b.past ? '#E1EFE4' : 'var(--color-bg-well)' }"
          />
          <div class="text-[9px] text-text-faint">{{ b.hour }}</div>
        </div>
      </div>

      <div v-if="timeHabits.length === 0" class="text-text-faint text-xs py-4 text-center">No time-based habits yet.</div>
      <div class="flex flex-col gap-2 mt-4">
        <div v-for="h in timeHabits" :key="h.id" class="flex items-center gap-2.5 px-2.5 py-2 bg-bg-well rounded group">
          <button
            class="w-5 h-5 rounded-full border-[1.5px] border-border-strong shrink-0"
            :class="h.done_today ? 'bg-ok border-ok' : ''"
            @click="habits.toggleHabit(h.id)"
          />
          <div class="flex-1 text-xs">{{ h.name }}</div>
          <div class="text-[10.5px] text-text-faint w-[70px]">{{ formatTime12h(h.schedule) }}</div>
          <div class="text-[10.5px] px-2 py-0.5 rounded-full bg-ok-bg text-ok font-semibold">🔥 {{ h.streak }}</div>
          <button class="opacity-0 group-hover:opacity-100 text-text-faint hover:text-error" @click="habits.deleteHabit(h.id)">
            <Trash2 :size="12" />
          </button>
        </div>
      </div>
    </div>

    <div class="bg-bg-card border border-border rounded p-4">
      <h2 class="text-xs uppercase tracking-wide text-text-dim m-0 mb-3">goal-based — last 26 weeks</h2>

      <div v-if="goalHabits.length === 0" class="text-text-faint text-xs py-4 text-center">No goal-based habits yet.</div>
      <div v-for="(h, i) in goalHabits" :key="h.id" class="grid grid-cols-[100px_1fr] gap-5" :class="i > 0 ? 'mt-3.5' : ''">
        <div class="group">
          <h4 class="text-[11.5px] m-0 mb-1.5 flex items-center gap-1.5">
            {{ h.name }}
            <button class="opacity-0 group-hover:opacity-100 text-text-faint hover:text-error" @click="habits.deleteHabit(h.id)">
              <Trash2 :size="11" />
            </button>
          </h4>
          <div class="text-[10px] text-text-faint mb-1.5">{{ h.weekly_target ? `${h.weekly_target}/wk target` : 'no target' }} · {{ h.this_week_count }} this week</div>
          <button
            class="text-[10px] text-info border border-info rounded px-2 py-0.5 hover:bg-info-bg"
            @click="habits.incrementHabit(h.id)"
          >
            +1 today
          </button>
        </div>
        <div class="grid gap-[3px]" style="grid-template-columns: repeat(26, minmax(0, 1fr))">
          <div
            v-for="cell in h.heatmap"
            :key="cell.date"
            class="aspect-square rounded-sm"
            :style="{ background: heatColor(cell.count) }"
            :title="`${cell.date}: ${cell.count}`"
          />
        </div>
      </div>

      <div v-if="goalHabits.length" class="flex items-center gap-1 mt-2.5 text-[10px] text-text-faint justify-end">
        less
        <div class="w-[9px] h-[9px] rounded-sm" style="background: var(--color-bg-well)" />
        <div class="w-[9px] h-[9px] rounded-sm" style="background: #cfe3d5" />
        <div class="w-[9px] h-[9px] rounded-sm" style="background: #8fc2a0" />
        <div class="w-[9px] h-[9px] rounded-sm" style="background: var(--color-ok)" />
        more
      </div>
    </div>
  </div>
</template>
