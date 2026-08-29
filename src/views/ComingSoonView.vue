<script setup lang="ts">
import { computed } from 'vue'
import { NAV_ITEMS } from '../nav'

const props = defineProps<{ navId: string }>()
const item = computed(() => NAV_ITEMS.find((n) => n.id === props.navId)!)
</script>

<template>
  <div class="flex-1 flex items-center justify-center p-10">
    <div class="text-center max-w-sm">
      <component :is="item.icon" :size="28" class="mx-auto mb-4 text-text-faint" />
      <div class="text-text font-semibold mb-1.5">{{ item.label }}</div>
      <div class="text-text-dim text-xs">
        <template v-if="item.phase != null">Ships in Phase {{ item.phase }} of the build plan.</template>
        <template v-else>Not yet scheduled in the build plan.</template>
      </div>
    </div>
  </div>
</template>
