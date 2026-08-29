<script setup lang="ts">
import { useRoute } from 'vue-router'
import { Search } from '@lucide/vue'
import { useSettingsStore } from '../../stores/settings'

const route = useRoute()
const settings = useSettingsStore()

const semesters = ['5', '6', '7', '8']
const years = [2025, 2026, 2027, 2028]

function onSemesterChange(e: Event) {
  settings.patchSettings({ semester: (e.target as HTMLSelectElement).value }).catch(() => {})
}
function onYearChange(e: Event) {
  settings.patchSettings({ year: Number((e.target as HTMLSelectElement).value) }).catch(() => {})
}
</script>

<template>
  <div class="flex items-center gap-4 px-5 py-2.5 border-b border-border bg-bg-card flex-wrap">
    <div class="text-ok font-semibold whitespace-nowrap">
      harshith@vault<span class="text-info">:~/{{ String(route.name ?? '') }}</span>$<span class="caret"></span>
    </div>
    <div class="flex-1"></div>

    <div class="flex items-center gap-1.5 text-text-dim text-xs">
      <span class="text-text-faint">SEMESTER=</span>
      <select
        class="bg-bg-well border border-border rounded text-text px-1.5 py-1 text-xs"
        :value="settings.settings?.semester ?? ''"
        @change="onSemesterChange"
      >
        <option v-for="s in semesters" :key="s" :value="s">{{ s }}</option>
      </select>
    </div>
    <div class="flex items-center gap-1.5 text-text-dim text-xs">
      <span class="text-text-faint">YEAR=</span>
      <select
        class="bg-bg-well border border-border rounded text-text px-1.5 py-1 text-xs"
        :value="settings.settings?.year ?? ''"
        @change="onYearChange"
      >
        <option v-for="y in years" :key="y" :value="y">{{ y }}</option>
      </select>
    </div>
    <div class="flex items-center gap-1.5 text-text-dim text-xs">
      <Search :size="12" class="text-text-faint" />
      <input
        type="text"
        placeholder="search vault... (⌘K)"
        class="bg-bg-well border border-border rounded text-text px-1.5 py-1 text-xs w-48"
      />
    </div>
  </div>
</template>
