<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { ChevronRight } from '@lucide/vue'
import { useQuizStore } from '../stores/quiz'
import { useVaultStore } from '../stores/vault'

const quiz = useQuizStore()
const vault = useVaultStore()
onMounted(() => vault.fetchTree())

const subjectFolders = computed(
  () => (vault.tree?.children ?? []).filter((c) => c.type === 'folder').map((c) => c.name).sort(),
)

const pasteText = ref('')
const editableName = ref('')
const editableSubject = ref('')

watch(
  () => quiz.result,
  (r) => {
    if (r) {
      editableName.value = r.suggested_name
      editableSubject.value = r.suggested_subject
    }
  },
)

async function onAnalyze() {
  if (!pasteText.value.trim()) return
  await quiz.analyze(pasteText.value)
}

async function onSave() {
  if (!quiz.result || !editableSubject.value) return
  await quiz.save(editableName.value, editableSubject.value, quiz.result.questions)
}

const placeholder = `Paste a whole Google Form (Cmd+A on the form, Cmd+V here) — lettered options are detected automatically, form chrome is ignored, and the AI infers every answer since Forms never shows the correct one.

Or paste a simple list, one option per line, blank line between questions:

1. What is the time complexity of binary search?
O(n)
O(log n) *
O(n^2)`
</script>

<template>
  <div class="p-5 max-w-[920px]">
    <h1 class="text-[15px] font-semibold m-0 mb-0.5">Quiz AI</h1>
    <span class="text-text-faint text-[11.5px] block mb-4">
      paste a Google Form (or any question dump) — get phrase + answer + explanation per question, auto-named and saved to the vault
    </span>

    <div class="bg-bg-card border border-border rounded p-3.5 mb-4.5">
      <textarea
        v-model="pasteText"
        :placeholder="placeholder"
        class="w-full h-36 bg-bg-well border border-border rounded p-2.5 resize-y focus:outline-none focus:border-info"
      />
      <div class="flex items-center gap-2.5 mt-2.5">
        <button
          class="bg-text text-bg-card rounded px-4 py-1.5 text-xs font-semibold disabled:opacity-50"
          :disabled="quiz.analyzing"
          @click="onAnalyze"
        >
          {{ quiz.analyzing ? 'Analyzing…' : 'Analyze quiz' }}
        </button>
        <span class="text-text-faint text-[11px]">
          Lettered options (A./B./C.) are detected in a raw form paste. Marks with * / (correct) are read as the
          answer key if present — otherwise AI infers it.
        </span>
      </div>
    </div>

    <div v-if="quiz.error" class="text-error text-xs mb-3">{{ quiz.error }}</div>

    <div v-if="quiz.savedPath" class="text-ok text-xs mb-3">
      Saved to vault at <code class="bg-ok-bg px-1 rounded">{{ quiz.savedPath }}</code>
    </div>

    <template v-if="quiz.result">
      <div class="flex items-center gap-2.5 mb-2.5">
        <span class="text-[11px] text-text-faint">#</span>
        <select
          v-model="editableSubject"
          class="bg-info-bg text-info border border-transparent rounded-full px-2 py-0.75 text-[11px] font-medium focus:outline-none focus:border-info"
        >
          <option v-if="!subjectFolders.includes(editableSubject)" :value="editableSubject">
            {{ editableSubject }} (AI suggestion — not a real folder)
          </option>
          <option v-for="s in subjectFolders" :key="s" :value="s">{{ s }}</option>
        </select>
        <input v-model="editableName" class="bg-bg-well border border-border rounded px-2 py-1 font-semibold w-70 text-xs" />
        <button
          class="ml-auto bg-ok text-white rounded px-3.5 py-1.5 text-xs font-semibold disabled:opacity-50"
          :disabled="quiz.saving || !editableSubject"
          @click="onSave"
        >
          {{ quiz.saving ? 'Saving…' : 'Save to vault' }}
        </button>
      </div>

      <div v-for="(q, i) in quiz.result.questions" :key="q.position" class="bg-bg-card border border-border rounded px-3.5 py-3 mb-2.5">
        <div class="text-[10.5px] text-text-faint mb-1">Q{{ i + 1 }}</div>
        <div class="text-[12.5px] mb-1.5 font-semibold">{{ q.question }}</div>
        <div class="text-xs text-ok font-semibold mb-1">✓ {{ q.answer }}</div>
        <details class="group">
          <summary class="cursor-pointer text-info text-[11.5px] list-none flex items-center gap-1 [&::-webkit-details-marker]:hidden">
            <ChevronRight :size="11" class="transition-transform group-open:rotate-90" />
            explanation
          </summary>
          <p class="mt-1.5 text-text-dim text-[11.5px] p-2 bg-bg-well rounded">{{ q.explanation }}</p>
        </details>
      </div>
    </template>
  </div>
</template>
