<script setup lang="ts">
// Literal tokens (not built from a template string) so Tailwind's scanner picks them up.
const SPAN_CLASS: Record<number, string> = {
  4: 'col-span-4',
  5: 'col-span-5',
  6: 'col-span-6',
  7: 'col-span-7',
  8: 'col-span-8',
  12: 'col-span-12',
}

const TAG_CLASS: Record<string, string> = {
  info: 'bg-info-bg text-info',
  warn: 'bg-warn-bg text-warn',
  error: 'bg-error-bg text-error',
  ok: 'bg-ok-bg text-ok',
}

const props = defineProps<{
  cardId: string
  title: string
  subtitle?: string
  tagText: string
  tagType: 'info' | 'warn' | 'error' | 'ok'
  span: number
  dragOver?: boolean
}>()

const emit = defineEmits<{
  dragstart: [cardId: string]
  dragend: []
  dragoverCard: [cardId: string]
  dragleaveCard: []
  dropCard: [cardId: string]
}>()
</script>

<template>
  <div
    class="bg-bg-card border border-border rounded flex flex-col min-w-0"
    :class="[SPAN_CLASS[props.span], props.dragOver ? 'outline outline-1.5 outline-dashed outline-border-strong -outline-offset-1' : '']"
    draggable="true"
    @dragstart="emit('dragstart', props.cardId)"
    @dragend="emit('dragend')"
    @dragover.prevent="emit('dragoverCard', props.cardId)"
    @dragleave="emit('dragleaveCard')"
    @drop.prevent="emit('dropCard', props.cardId)"
  >
    <div class="flex items-center gap-2 px-3 py-2 border-b border-border cursor-grab active:cursor-grabbing select-none">
      <span class="flex gap-1 shrink-0">
        <span class="w-1.5 h-1.5 rounded-full bg-border-strong" />
        <span class="w-1.5 h-1.5 rounded-full bg-border-strong" />
        <span class="w-1.5 h-1.5 rounded-full bg-border-strong" />
      </span>
      <span class="text-text-dim text-xs">
        <b class="text-text font-semibold">{{ title }}</b>{{ subtitle }}
      </span>
      <span class="ml-auto text-[10px] px-1.5 py-0.5 rounded-full whitespace-nowrap" :class="TAG_CLASS[props.tagType]">
        {{ tagText }}
      </span>
    </div>
    <div class="p-3 flex-1">
      <slot />
    </div>
  </div>
</template>
