<script setup lang="ts">
import { useSubjectsStore } from '../../stores/subjects'

const subjects = useSubjectsStore()
</script>

<template>
  <div v-if="subjects.subjects.length === 0" class="h-full min-h-[80px] flex items-center justify-center text-text-faint text-[11px] text-center px-2">
    No subjects yet — add one on the Settings page.
  </div>
  <div v-else class="space-y-1.5">
    <div v-for="s in subjects.subjects" :key="s.id" class="flex items-center gap-2 text-[11.5px]">
      <span class="w-2.5 h-2.5 rounded-full shrink-0" :style="{ background: s.color }" />
      <span class="flex-1 truncate">{{ s.name }}</span>
    </div>
  </div>
</template>
