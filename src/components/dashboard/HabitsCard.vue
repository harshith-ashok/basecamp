<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useHabitsStore } from '../../stores/habits'

const habits = useHabitsStore()
onMounted(() => habits.fetchHabits())

const timeHabits = computed(() => habits.habits.filter((h) => h.kind === 'time'))
const doneCount = computed(() => timeHabits.value.filter((h) => h.done_today).length)
</script>

<template>
  <div v-if="timeHabits.length === 0" class="h-full min-h-[80px] flex items-center justify-center text-text-faint text-[11px] text-center px-2">
    No habits yet — add one on the Habits page.
  </div>
  <div v-else class="space-y-1.5">
    <div v-for="h in timeHabits.slice(0, 4)" :key="h.id" class="flex items-center gap-2 text-[11.5px]">
      <span class="w-2.5 h-2.5 rounded-full shrink-0" :class="h.done_today ? 'bg-ok' : 'bg-bg-well border border-border-strong'" />
      <span class="flex-1 truncate">{{ h.name }}</span>
      <span class="text-text-faint text-[10px]">🔥{{ h.streak }}</span>
    </div>
    <div class="text-text-faint text-[10px] pt-1">{{ doneCount }}/{{ timeHabits.length }} done today</div>
  </div>
</template>
