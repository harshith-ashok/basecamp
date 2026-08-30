<script setup lang="ts">
import { onMounted, reactive, ref, watch } from 'vue'
import { Plus, Download, Upload, Sparkles } from '@lucide/vue'
import { useSettingsStore } from '../stores/settings'
import { useSubjectsStore } from '../stores/subjects'

const settingsStore = useSettingsStore()
const subjects = useSubjectsStore()

const form = reactive({
  vault_folder_path: '',
  master_note_path: '',
  semester: '',
  year: '' as string | number,
  quiet_hours_start: '',
  quiet_hours_end: '',
  ollama_model: '',
  vision_model: '',
  nudges_enabled: true,
})

function syncFormFromStore() {
  const s = settingsStore.settings
  if (!s) return
  form.vault_folder_path = s.vault_folder_path ?? ''
  form.master_note_path = s.master_note_path ?? ''
  form.semester = s.semester ?? ''
  form.year = s.year ?? ''
  form.quiet_hours_start = s.quiet_hours_start ?? ''
  form.quiet_hours_end = s.quiet_hours_end ?? ''
  form.ollama_model = s.ollama_model ?? ''
  form.vision_model = s.vision_model ?? ''
  form.nudges_enabled = s.nudges_enabled ?? true
}
watch(() => settingsStore.settings, syncFormFromStore, { immediate: true })

const ollamaModels = ref<string[]>([])
const visionModels = ref<string[]>([])
const saved = ref(false)

onMounted(async () => {
  await settingsStore.fetchSettings()
  await subjects.fetchSubjects()
  const [chatRes, visionRes] = await Promise.all([
    fetch('/api/settings/ollama-models'),
    fetch('/api/settings/vision-models'),
  ])
  ollamaModels.value = await chatRes.json()
  visionModels.value = await visionRes.json()
})

const saveError = ref<string | null>(null)

async function saveChanges() {
  saveError.value = null
  try {
    await settingsStore.patchSettings({
      vault_folder_path: form.vault_folder_path,
      master_note_path: form.master_note_path || null,
      semester: form.semester || null,
      year: form.year ? Number(form.year) : null,
      quiet_hours_start: form.quiet_hours_start || null,
      quiet_hours_end: form.quiet_hours_end || null,
      ollama_model: form.ollama_model || null,
      vision_model: form.vision_model || null,
      nudges_enabled: form.nudges_enabled,
    })
  } catch (e) {
    // On failure, nothing was saved — re-sync the form back to the last
    // known-good server state so a bad "Vault folder" edit doesn't linger
    // in the input looking like it might have taken effect.
    syncFormFromStore()
    saveError.value = e instanceof Error ? e.message : String(e)
    return
  }
  saved.value = true
  setTimeout(() => (saved.value = false), 1500)
}

// --- subjects: commit immediately, per-row (not gated behind Save) ---
const newSubjectName = ref('')
const newSubjectColor = ref('#2A5DB0')

async function addSubject() {
  if (!newSubjectName.value.trim()) return
  await subjects.createSubject(newSubjectName.value.trim(), newSubjectColor.value)
  newSubjectName.value = ''
}

const syncingSubjects = ref(false)
const syncError = ref<string | null>(null)
const syncResult = ref<string | null>(null)

async function syncSubjectsFromTags() {
  syncingSubjects.value = true
  syncError.value = null
  syncResult.value = null
  try {
    const { created } = await subjects.syncFromTags()
    syncResult.value = created.length
      ? `Added ${created.length} subject${created.length === 1 ? '' : 's'}: ${created.map((s) => s.name).join(', ')}`
      : 'No new tags found — every real vault tag already has a subject.'
  } catch (e) {
    syncError.value = e instanceof Error ? e.message : String(e)
  } finally {
    syncingSubjects.value = false
  }
}

// --- export / import ---
function exportSettings() {
  const payload = {
    settings: settingsStore.settings,
    subjects: subjects.subjects.map((s) => ({ name: s.name, color: s.color })),
  }
  const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = 'basecamp-settings.json'
  a.click()
  URL.revokeObjectURL(url)
}

const importInput = ref<HTMLInputElement | null>(null)
async function onImportFile(e: Event) {
  const file = (e.target as HTMLInputElement).files?.[0]
  if (!file) return
  const text = await file.text()
  try {
    const data = JSON.parse(text)
    if (data.settings) {
      await settingsStore.patchSettings(data.settings)
      syncFormFromStore()
    }
    if (Array.isArray(data.subjects)) {
      for (const s of data.subjects) {
        if (!subjects.hasColor(s.name)) await subjects.createSubject(s.name, s.color)
      }
    }
  } catch {
    // malformed file — silently ignore rather than crash the page
  }
  ;(e.target as HTMLInputElement).value = ''
}

const semesters = ['5', '6', '7', '8']
const years = [2025, 2026, 2027, 2028]

// --- AI-generated master note ---
const generatingMaster = ref(false)
const masterNoteError = ref<string | null>(null)
const masterNoteSavedPath = ref<string | null>(null)

async function generateMasterNote(confirmOverwrite = false) {
  masterNoteError.value = null
  if (!confirmOverwrite) masterNoteSavedPath.value = null
  generatingMaster.value = true
  try {
    // Backend reads vault_folder_path / master_note_path from the saved
    // Settings row, so persist whatever's currently in the form first —
    // otherwise "Generate" could act on stale values.
    await settingsStore.patchSettings({
      vault_folder_path: form.vault_folder_path,
      master_note_path: form.master_note_path || null,
    })
    const res = await fetch('/api/settings/generate-master-note', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ confirm: confirmOverwrite }),
    })
    if (res.status === 409) {
      const body = await res.json()
      if (confirm(`${body.detail}\n\nOverwrite it?`)) {
        await generateMasterNote(true)
      }
      return
    }
    if (!res.ok) {
      const body = await res.json().catch(() => ({}))
      throw new Error(body.detail || `Failed (${res.status})`)
    }
    const data = await res.json()
    masterNoteSavedPath.value = data.path
    form.master_note_path = data.path
  } catch (e) {
    masterNoteError.value = e instanceof Error ? e.message : String(e)
  } finally {
    generatingMaster.value = false
  }
}
</script>

<template>
  <div class="p-5 max-w-[700px]">
    <h1 class="text-[15px] font-semibold m-0 mb-0.5">Settings</h1>
    <span class="text-text-faint text-[11.5px] block mb-4">everything here is scoped to one vault folder — pick it once, the rest follows</span>

    <div class="bg-bg-card border border-border rounded p-4 mb-3.5">
      <h2 class="text-[11.5px] uppercase tracking-wide text-text-dim m-0 mb-3">vault</h2>
      <div class="flex items-center gap-3 mb-1.5">
        <label class="w-[170px] shrink-0 text-text-dim text-xs">Vault folder</label>
        <input v-model="form.vault_folder_path" type="text" placeholder="e.g. year-3 — leave blank for the whole vault" class="flex-1 bg-bg-well border border-border rounded px-2.5 py-1.5 text-xs" />
      </div>
      <div class="text-[10.5px] text-text-faint mb-3">
        A folder name <em>inside</em> your vault — not a filesystem path. Obsidian's plugin already knows where the vault lives on disk.
      </div>
      <div class="flex items-center gap-3 mb-1.5">
        <label class="w-[170px] shrink-0 text-text-dim text-xs">Master note</label>
        <input v-model="form.master_note_path" type="text" placeholder="e.g. uni/_master.md" class="flex-1 bg-bg-well border border-border rounded px-2.5 py-1.5 text-xs" />
        <button
          class="shrink-0 flex items-center gap-1.5 text-[11px] text-info border border-info rounded px-2.5 py-1.5 hover:bg-info-bg disabled:opacity-50"
          :disabled="generatingMaster"
          @click="generateMasterNote()"
        >
          <Sparkles :size="11" /> {{ generatingMaster ? 'Generating…' : 'Generate with AI' }}
        </button>
      </div>
      <div class="mb-3">
        <div v-if="masterNoteError" class="text-error text-[11px]">{{ masterNoteError }}</div>
        <div v-else-if="masterNoteSavedPath" class="text-ok text-[11px]">
          Written to <code class="bg-ok-bg px-1 rounded">{{ masterNoteSavedPath }}</code>
        </div>
        <div v-else class="text-text-faint text-[10.5px]">
          Explores "Vault folder" above with AI and drafts a Map-of-Content index note there.
        </div>
      </div>
      <div class="flex items-center gap-3 mb-3">
        <label class="w-[170px] shrink-0 text-text-dim text-xs">Semester</label>
        <select v-model="form.semester" class="flex-1 bg-bg-well border border-border rounded px-2.5 py-1.5 text-xs">
          <option value="">—</option>
          <option v-for="s in semesters" :key="s" :value="s">{{ s }}</option>
        </select>
      </div>
      <div class="flex items-center gap-3">
        <label class="w-[170px] shrink-0 text-text-dim text-xs">Academic year</label>
        <select v-model="form.year" class="flex-1 bg-bg-well border border-border rounded px-2.5 py-1.5 text-xs">
          <option value="">—</option>
          <option v-for="y in years" :key="y" :value="y">{{ y }}</option>
        </select>
      </div>
    </div>

    <div class="bg-bg-card border border-border rounded p-4 mb-3.5">
      <div class="flex items-center justify-between mb-3">
        <h2 class="text-[11.5px] uppercase tracking-wide text-text-dim m-0">subjects &amp; colors</h2>
        <button
          class="shrink-0 flex items-center gap-1.5 text-[11px] text-info border border-info rounded px-2.5 py-1 hover:bg-info-bg disabled:opacity-50"
          :disabled="syncingSubjects"
          @click="syncSubjectsFromTags"
        >
          <Sparkles :size="11" /> {{ syncingSubjects ? 'Scanning vault…' : 'Sync from vault tags' }}
        </button>
      </div>
      <div class="text-[10.5px] text-text-faint mb-3">
        Creates a subject for every real frontmatter tag used in your notes (skips <code class="bg-bg-well px-1 rounded">year-3</code>/<code class="bg-bg-well px-1 rounded">uni</code>) — colors are auto-assigned and can be changed below.
      </div>
      <div v-if="syncError" class="text-error text-[11px] mb-3">{{ syncError }}</div>
      <div v-else-if="syncResult" class="text-ok text-[11px] mb-3">{{ syncResult }}</div>
      <div v-for="s in subjects.subjects" :key="s.id" class="flex items-center gap-2.5 py-1.5 border-b border-border last:border-b-0">
        <input
          type="color"
          :value="s.color"
          class="w-[18px] h-[18px] border-none bg-transparent p-0 cursor-pointer"
          @change="subjects.updateColor(s.id, ($event.target as HTMLInputElement).value)"
        />
        <span class="flex-1 text-xs">{{ s.name }}</span>
        <button class="text-error text-[11px] hover:underline" @click="subjects.removeSubject(s.id)">remove</button>
      </div>
      <div class="flex gap-2 mt-2.5">
        <input v-model="newSubjectName" type="text" placeholder="new subject tag..." class="flex-1 bg-bg-well border border-border rounded px-2 py-1.5 text-xs" @keydown.enter="addSubject" />
        <input v-model="newSubjectColor" type="color" class="w-8 border-none bg-transparent p-0 cursor-pointer" />
        <button class="bg-text text-bg-card rounded px-3 text-xs font-semibold flex items-center gap-1" @click="addSubject">
          <Plus :size="12" /> Add
        </button>
      </div>
    </div>

    <div class="bg-bg-card border border-border rounded p-4 mb-3.5">
      <h2 class="text-[11.5px] uppercase tracking-wide text-text-dim m-0 mb-3">notifications</h2>
      <div class="flex items-center gap-3 mb-3">
        <label class="w-[170px] shrink-0 text-text-dim text-xs">Nudges enabled</label>
        <button
          class="relative w-[34px] h-[18px] rounded-full shrink-0 transition-colors"
          :class="form.nudges_enabled ? 'bg-ok' : 'bg-border-strong'"
          @click="form.nudges_enabled = !form.nudges_enabled"
        >
          <span class="absolute top-0.5 w-3.5 h-3.5 bg-white rounded-full transition-all" :class="form.nudges_enabled ? 'left-[18px]' : 'left-0.5'" />
        </button>
      </div>
      <div class="flex items-center gap-3">
        <label class="w-[170px] shrink-0 text-text-dim text-xs">Quiet hours</label>
        <input v-model="form.quiet_hours_start" type="time" class="bg-bg-well border border-border rounded px-2.5 py-1.5 text-xs" />
        <span class="text-text-faint text-xs">–</span>
        <input v-model="form.quiet_hours_end" type="time" class="bg-bg-well border border-border rounded px-2.5 py-1.5 text-xs" />
      </div>
    </div>

    <div class="bg-bg-card border border-border rounded p-4 mb-3.5">
      <h2 class="text-[11.5px] uppercase tracking-wide text-text-dim m-0 mb-3">ai</h2>
      <div class="flex items-center gap-3 mb-3">
        <label class="w-[170px] shrink-0 text-text-dim text-xs">Model</label>
        <select v-model="form.ollama_model" class="flex-1 bg-bg-well border border-border rounded px-2.5 py-1.5 text-xs">
          <option value="">(server default)</option>
          <option v-for="m in ollamaModels" :key="m" :value="m">{{ m }}</option>
        </select>
      </div>
      <div class="flex items-center gap-3">
        <label class="w-[170px] shrink-0 text-text-dim text-xs">Vision model (image OCR)</label>
        <select v-model="form.vision_model" class="flex-1 bg-bg-well border border-border rounded px-2.5 py-1.5 text-xs">
          <option value="">(default — gemma4:31b-cloud)</option>
          <option v-for="m in visionModels" :key="m" :value="m">{{ m }}</option>
        </select>
      </div>
      <div class="text-[10.5px] text-text-faint mt-1.5">
        Used to read text/content out of images pasted into Dump space before AI proposes a subject. Cloud models only — much faster than local vision inference.
      </div>
    </div>

    <div class="flex items-center gap-2.5">
      <button class="bg-text text-bg-card rounded px-3.5 py-1.5 text-xs font-semibold" @click="saveChanges">
        {{ saved ? 'Saved ✓' : 'Save changes' }}
      </button>
      <button class="bg-bg-well border border-border rounded px-3.5 py-1.5 text-xs text-text-dim flex items-center gap-1.5" @click="exportSettings">
        <Download :size="12" /> Export settings (.json)
      </button>
      <button class="bg-bg-well border border-border rounded px-3.5 py-1.5 text-xs text-text-dim flex items-center gap-1.5" @click="importInput?.click()">
        <Upload :size="12" /> Import settings
      </button>
      <input ref="importInput" type="file" accept="application/json" class="hidden" @change="onImportFile" />
    </div>
    <div v-if="saveError" class="text-error text-[11px] mt-2 max-w-[600px]">{{ saveError }}</div>
  </div>
</template>
