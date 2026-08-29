<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import MarkdownIt from 'markdown-it'
import DOMPurify from 'dompurify'
import { formatDistanceToNow } from 'date-fns'
import { ExternalLink } from '@lucide/vue'
import { fileGlyph, fileKind } from '../../lib/fileKind'
import type { TreeNode } from '../../stores/vault'
import { useSubjectsStore } from '../../stores/subjects'
import ExcalidrawPreview from './ExcalidrawPreview.vue'

const subjects = useSubjectsStore()

interface NoteJson {
  content: string
  frontmatter: Record<string, unknown>
  tags: string[]
  stat: { ctime: number; mtime: number; size: number }
  path: string
}

const props = defineProps<{ node: TreeNode }>()

const md = new MarkdownIt({ html: false, linkify: true })

const loading = ref(false)
const error = ref<string | null>(null)
const noteData = ref<NoteJson | null>(null)
const excalidrawElements = ref<unknown[] | null>(null)

const kind = computed(() => fileKind(props.node.name))
const rawUrl = computed(() => `/api/vault/file?path=${encodeURIComponent(props.node.path)}`)

const renderedHtml = computed(() => {
  if (!noteData.value) return ''
  const body = noteData.value.content.replace(/^---\n[\s\S]*?\n---\n/, '')
  return DOMPurify.sanitize(md.render(body))
})

async function load() {
  error.value = null
  noteData.value = null
  excalidrawElements.value = null
  if (kind.value !== 'markdown') return

  loading.value = true
  try {
    const res = await fetch(`/api/vault/note?path=${encodeURIComponent(props.node.path)}`)
    if (!res.ok) throw new Error(`Couldn't load this note (${res.status}).`)
    const data: NoteJson = await res.json()
    noteData.value = data

    if (data.frontmatter?.['excalidraw-plugin'] === 'parsed') {
      const sceneRes = await fetch(`/api/vault/excalidraw?path=${encodeURIComponent(props.node.path)}`)
      if (sceneRes.ok) {
        const scene = await sceneRes.json()
        excalidrawElements.value = scene.elements ?? []
      }
    }
  } catch (e) {
    error.value = e instanceof Error ? e.message : String(e)
  } finally {
    loading.value = false
  }
}

watch(() => props.node.path, load, { immediate: true })

async function openInObsidian() {
  await fetch(`/api/vault/open?path=${encodeURIComponent(props.node.path)}`, { method: 'POST' })
}
</script>

<template>
  <div>
    <div class="text-[11px] text-text-faint mb-3.5">
      vault / <b class="text-text">{{ props.node.path }}</b>
    </div>

    <div class="flex items-center gap-2.5 mb-3.5">
      <h1 class="text-base font-semibold m-0">{{ props.node.name.replace(/\.md$/, '') }}</h1>
      <div v-if="noteData" class="flex gap-1.5 flex-wrap">
        <span
          v-for="tag in noteData.tags"
          :key="tag"
          class="text-[10.5px] px-2 py-0.5 rounded-full border"
          :style="{ borderColor: subjects.colorFor(tag), color: subjects.colorFor(tag) }"
        >
          #{{ tag }}
        </span>
      </div>
      <button
        class="ml-auto flex items-center gap-1.5 text-[11px] text-info border border-info rounded px-2.5 py-1 hover:bg-info-bg"
        @click="openInObsidian"
      >
        <ExternalLink :size="11" /> Open in Obsidian
      </button>
    </div>

    <div v-if="kind === 'markdown'" class="bg-bg-card border border-border rounded p-5.5 text-[12.5px]">
      <div v-if="loading" class="text-text-faint text-xs">loading…</div>
      <div v-else-if="error" class="text-error text-xs">{{ error }}</div>
      <template v-else-if="noteData">
        <div v-if="Object.keys(noteData.frontmatter).length" class="bg-bg-well rounded p-2.5 text-[11px] text-text-faint mb-4 space-y-1">
          <div v-for="(value, key) in noteData.frontmatter" :key="key" class="flex gap-2">
            <span class="text-text-dim min-w-[70px] shrink-0 whitespace-nowrap">{{ key }}</span>
            <span class="truncate">{{ Array.isArray(value) ? value.join(', ') : String(value) }}</span>
          </div>
          <div class="flex gap-2">
            <span class="text-text-dim min-w-[70px] shrink-0 whitespace-nowrap">updated</span>
            <span>{{ formatDistanceToNow(noteData.stat.mtime, { addSuffix: true }) }}</span>
          </div>
        </div>

        <ExcalidrawPreview v-if="excalidrawElements" :elements="(excalidrawElements as any)" />
        <div v-else class="prose-note" v-html="renderedHtml" />
      </template>
    </div>

    <img v-else-if="kind === 'image'" :src="rawUrl" :alt="props.node.name" class="max-w-full rounded border border-border" />

    <iframe v-else-if="kind === 'pdf'" :src="rawUrl" class="w-full h-[75vh] rounded border border-border bg-bg-card" />

    <div v-else class="flex flex-col items-center justify-center gap-2 h-64 text-text-faint text-xs text-center">
      <div class="text-2xl">{{ fileGlyph(props.node.name) }}</div>
      <div>{{ props.node.name }} — preview not rendered here, opens in Obsidian</div>
    </div>
  </div>
</template>

<style scoped>
.prose-note :deep(h1),
.prose-note :deep(h2),
.prose-note :deep(h3) {
  font-size: 13px;
  margin: 18px 0 8px;
}
.prose-note :deep(h1:first-child),
.prose-note :deep(h2:first-child),
.prose-note :deep(h3:first-child) {
  margin-top: 0;
}
.prose-note :deep(p) {
  margin: 0 0 10px;
  color: var(--color-text-dim);
}
.prose-note :deep(code) {
  background: var(--color-bg-well);
  padding: 1px 5px;
  border-radius: 2px;
  font-size: 11.5px;
}
.prose-note :deep(ul),
.prose-note :deep(ol) {
  margin: 0 0 10px;
  padding-left: 18px;
  color: var(--color-text-dim);
}
.prose-note :deep(blockquote) {
  margin: 0 0 10px;
  padding-left: 10px;
  border-left: 2px solid var(--color-border-strong);
  color: var(--color-text-faint);
}
.prose-note :deep(a) {
  color: var(--color-info);
}
</style>
