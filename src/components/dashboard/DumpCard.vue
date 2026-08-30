<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useDumpStore } from '../../stores/dump'

const dump = useDumpStore()
onMounted(() => dump.fetchItems())

const pending = computed(() => dump.items.filter((i) => i.status === 'pending'))
</script>

<template>
  <div v-if="pending.length === 0" class="h-full min-h-[80px] flex items-center justify-center text-text-faint text-[11px] text-center px-2">
    Review queue is empty.
  </div>
  <div v-else class="space-y-1.5">
    <div v-for="item in pending.slice(0, 4)" :key="item.id" class="text-[11.5px] truncate">
      {{ item.content_type === 'text' ? item.content.slice(0, 40) : item.content.split('/').pop() }}
    </div>
  </div>
</template>
