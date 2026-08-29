import { defineStore } from 'pinia'
import { ref } from 'vue'

export interface TreeNode {
  name: string
  type: 'folder' | 'file'
  path: string
  children?: TreeNode[]
}

export const useVaultStore = defineStore('vault', () => {
  const tree = ref<TreeNode | null>(null)
  const treeLoaded = ref(false)
  const treeError = ref<string | null>(null)

  async function fetchTree() {
    if (treeLoaded.value || treeError.value) return
    try {
      const res = await fetch('/api/vault/tree')
      if (!res.ok) throw new Error(`vault tree request failed (${res.status})`)
      tree.value = await res.json()
      treeLoaded.value = true
    } catch (e) {
      treeError.value = e instanceof Error ? e.message : String(e)
    }
  }

  return { tree, treeLoaded, treeError, fetchTree }
})
