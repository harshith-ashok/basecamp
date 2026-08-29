<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useVaultStore, type TreeNode } from '../stores/vault'
import FileTree from '../components/explorer/FileTree.vue'
import NotePreview from '../components/explorer/NotePreview.vue'

const vault = useVaultStore()
onMounted(() => vault.fetchTree())

const selected = ref<TreeNode | null>(null)
function onSelect(node: TreeNode) {
  selected.value = node
}
</script>

<template>
  <div class="flex-1 grid grid-cols-[340px_1fr] min-h-0">
    <div class="border-r border-border overflow-y-auto p-3 bg-bg-card">
      <div v-if="vault.treeError" class="text-error text-xs p-2">
        Vault unreachable: {{ vault.treeError }}
      </div>
      <div v-else-if="!vault.treeLoaded" class="text-text-faint text-xs p-2">loading vault tree…</div>
      <FileTree v-else-if="vault.tree" :node="vault.tree" :selected-path="selected?.path" @select="onSelect" />
    </div>

    <div class="overflow-y-auto p-6">
      <NotePreview v-if="selected" :node="selected" />
      <div v-else class="h-full flex items-center justify-center text-text-faint text-xs">
        select a note on the left to preview it here
      </div>
    </div>
  </div>
</template>
