<script setup lang="ts">
import { fileGlyph } from '../../lib/fileKind'
import type { TreeNode } from '../../stores/vault'

const props = defineProps<{
  node: TreeNode
  selectedPath?: string
}>()
const emit = defineEmits<{ select: [node: TreeNode] }>()
</script>

<template>
  <template v-for="child in props.node.children" :key="child.path">
    <details v-if="child.type === 'folder'" class="group mb-0.5">
      <summary
        class="flex items-center gap-1.5 px-1.5 py-1 rounded text-xs text-text cursor-pointer list-none hover:bg-bg-well [&::-webkit-details-marker]:hidden"
      >
        <span class="inline-block w-2.5 text-[10px] text-text-faint transition-transform group-open:rotate-90">▸</span>
        <span class="truncate">{{ child.name }}</span>
        <span class="ml-auto text-[10px] text-text-faint shrink-0">{{ child.children?.length ?? 0 }}</span>
      </summary>
      <div class="ml-4 border-l border-border pl-2">
        <FileTree :node="child" :selected-path="props.selectedPath" @select="emit('select', $event)" />
      </div>
    </details>
    <div
      v-else
      class="flex items-center gap-1.5 px-1.5 py-1 rounded text-xs cursor-pointer"
      :class="props.selectedPath === child.path ? 'bg-info-bg text-info' : 'text-text-dim hover:bg-bg-well'"
      @click="emit('select', child)"
    >
      <span class="w-3 text-center text-text-faint shrink-0">{{ fileGlyph(child.name) }}</span>
      <span class="flex-1 truncate">{{ child.name }}</span>
    </div>
  </template>
</template>
