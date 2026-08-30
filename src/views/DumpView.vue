<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { Download, Check, X } from '@lucide/vue'
import { useDumpStore, type DumpItem } from '../stores/dump'
import { useVaultStore } from '../stores/vault'
import { useSubjectsStore } from '../stores/subjects'

const dump = useDumpStore()
const vault = useVaultStore()
const subjects = useSubjectsStore()
onMounted(() => {
  dump.fetchItems()
  vault.fetchTree()
})

const subjectFolders = computed(
  () => (vault.tree?.children ?? []).filter((c) => c.type === 'folder').map((c) => c.name).sort(),
)

const text = ref('')
const dragging = ref(false)
const fileInput = ref<HTMLInputElement | null>(null)

async function onDrop(e: DragEvent) {
  dragging.value = false
  const file = e.dataTransfer?.files?.[0]
  if (file) await dump.submitFile(file)
}
async function onFileChange(e: Event) {
  const file = (e.target as HTMLInputElement).files?.[0]
  if (file) await dump.submitFile(file)
  ;(e.target as HTMLInputElement).value = ''
}
async function pushText() {
  if (!text.value.trim()) return
  await dump.submitText(text.value.trim())
  text.value = ''
}

const pending = computed(() => dump.items.filter((i) => i.status === 'pending'))
const confirmedBySubject = computed(() => {
  const groups = new Map<string, DumpItem[]>()
  for (const item of dump.items) {
    if (item.status !== 'confirmed' || !item.confirmed_subject) continue
    if (!groups.has(item.confirmed_subject)) groups.set(item.confirmed_subject, [])
    groups.get(item.confirmed_subject)!.push(item)
  }
  return groups
})

function itemGlyph(item: DumpItem): string {
  return item.content_type === 'image' ? '🖼' : item.content_type === 'pdf' ? '📄' : '✎'
}
function itemName(item: DumpItem): string {
  if (item.content_type === 'text') {
    const preview = item.content.slice(0, 60)
    return `pasted text — "${preview}${item.content.length > 60 ? '…' : ''}"`
  }
  return item.content.split('/').pop() ?? item.content
}
function fileBasename(item: DumpItem): string {
  return item.vault_path?.split('/').pop() ?? item.content.split('/').pop() ?? ''
}

const selectedSubject = ref<Record<number, string>>({})
function subjectFor(item: DumpItem): string {
  return (
    selectedSubject.value[item.id] ??
    (item.suggested_subject && item.suggested_subject !== 'unsorted' ? item.suggested_subject : '')
  )
}
async function confirm(item: DumpItem) {
  const subject = subjectFor(item)
  if (!subject) return
  await dump.confirmItem(item.id, subject)
}
</script>

<template>
  <div class="p-5 grid grid-cols-[1fr_1.3fr] gap-4.5 items-start">
    <div class="col-span-2">
      <h1 class="text-[15px] font-semibold m-0 mb-0.5">Dump space</h1>
      <span class="text-text-faint text-[11.5px]">
        paste anything — screenshots, PDFs, WhatsApp forwards, plain text. AI guesses the subject; nothing files itself without your OK.
      </span>
    </div>

    <div>
      <div
        class="bg-bg-card border-[1.5px] border-dashed rounded p-7.5 text-center text-xs cursor-pointer"
        :class="dragging ? 'border-info bg-info-bg text-info' : 'border-border-strong text-text-faint'"
        @dragenter.prevent="dragging = true"
        @dragover.prevent="dragging = true"
        @dragleave.prevent="dragging = false"
        @drop.prevent="onDrop"
        @click="fileInput?.click()"
      >
        <Download :size="22" class="mx-auto mb-2" />
        drop images / PDFs here, or click to browse
        <input ref="fileInput" type="file" accept="image/*,application/pdf" class="hidden" @change="onFileChange" />
      </div>

      <textarea
        v-model="text"
        class="w-full h-24 mt-3 bg-bg-well border border-border rounded p-2.5 focus:outline-none focus:border-info"
        placeholder="...or paste text directly"
      />
      <button class="mt-2 bg-text text-bg-card rounded px-3.5 py-1.5 text-xs font-semibold" @click="pushText">
        Add to review queue
      </button>

      <div class="mt-4.5">
        <h3 class="text-xs m-0 mb-2">already sorted</h3>
        <div v-if="confirmedBySubject.size === 0" class="text-text-faint text-[11px]">Nothing filed yet.</div>
        <div v-for="[subject, subjItems] in confirmedBySubject" :key="subject" class="mb-2.5">
          <div class="text-[10.5px] font-semibold mb-1 flex items-center gap-1.5">
            <span class="w-1.75 h-1.75 rounded-full" :style="{ background: subjects.colorFor(subject) }" />
            {{ subject }} ({{ subjItems.length }} item{{ subjItems.length === 1 ? '' : 's' }})
          </div>
          <div class="flex flex-wrap gap-1.5">
            <span
              v-for="item in subjItems.slice(0, 3)"
              :key="item.id"
              class="text-[10.5px] bg-bg-card border border-border rounded-full px-2 py-0.5 text-text-dim"
            >
              {{ fileBasename(item) }}
            </span>
            <span
              v-if="subjItems.length > 3"
              class="text-[10.5px] bg-bg-card border border-border rounded-full px-2 py-0.5 text-text-dim"
            >
              +{{ subjItems.length - 3 }} more
            </span>
          </div>
        </div>
      </div>
    </div>

    <div>
      <div class="flex items-center gap-2 mb-2">
        <h3 class="text-xs m-0">review queue</h3>
        <span class="text-[10.5px] bg-warn-bg text-warn rounded-full px-1.75 py-0.5">{{ pending.length }} waiting</span>
      </div>

      <div v-if="pending.length === 0" class="text-text-faint text-[11px]">Nothing waiting for review.</div>
      <div v-for="item in pending" :key="item.id" class="bg-bg-card border border-border rounded px-3 py-2.5 mb-2 flex items-center gap-2.5">
        <div class="w-8.5 h-8.5 rounded bg-bg-well flex items-center justify-center text-base shrink-0">{{ itemGlyph(item) }}</div>
        <div class="flex-1 min-w-0">
          <div class="text-xs truncate">{{ itemName(item) }}</div>
          <div class="text-[10.5px] text-text-faint mt-0.5">
            <template v-if="item.suggested_subject && item.suggested_subject !== 'unsorted'">
              guessed: <b class="text-text">{{ item.suggested_subject }}</b>
            </template>
            <template v-else>no confident match — pick a subject</template>
          </div>
        </div>
        <select
          :value="subjectFor(item)"
          class="bg-bg-well border border-border rounded px-1.5 py-1 text-[11px]"
          @change="selectedSubject[item.id] = ($event.target as HTMLSelectElement).value"
        >
          <option value="" disabled>— choose —</option>
          <option v-for="s in subjectFolders" :key="s" :value="s">{{ s }}</option>
        </select>
        <button
          class="bg-ok-bg text-ok border border-ok rounded px-2.5 py-1 text-[11px] flex items-center gap-1 disabled:opacity-40"
          :disabled="!subjectFor(item)"
          @click="confirm(item)"
        >
          <Check :size="11" /> Confirm
        </button>
        <button class="text-text-faint hover:text-error" @click="dump.rejectItem(item.id)">
          <X :size="14" />
        </button>
      </div>
    </div>
  </div>
</template>
