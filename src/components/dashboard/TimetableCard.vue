<script setup lang="ts">
import { ref } from 'vue'
import { useSettingsStore } from '../../stores/settings'

const settings = useSettingsStore()
const fileInput = ref<HTMLInputElement | null>(null)
const uploading = ref(false)
const error = ref<string | null>(null)

async function onFileChange(e: Event) {
  const file = (e.target as HTMLInputElement).files?.[0]
  if (!file) return
  uploading.value = true
  error.value = null
  try {
    await settings.uploadTimetable(file)
  } catch (err) {
    error.value = err instanceof Error ? err.message : String(err)
  } finally {
    uploading.value = false
  }
}
</script>

<template>
  <div
    class="relative border border-dashed border-border-strong rounded h-[158px] flex items-center justify-center text-center text-text-faint text-[11px] overflow-hidden cursor-pointer"
    :style="{
      backgroundImage:
        'repeating-linear-gradient(90deg, var(--color-bg-well) 0 1px, transparent 1px 68px), repeating-linear-gradient(0deg, var(--color-bg-well) 0 1px, transparent 1px 26px)',
    }"
    @click="fileInput?.click()"
  >
    <img
      v-if="settings.settings?.timetable_image_path"
      :src="settings.settings.timetable_image_path"
      alt="Weekly timetable"
      class="absolute inset-0 w-full h-full object-contain bg-bg-card"
    />
    <span v-else class="bg-bg-card px-2 py-0.5 border border-border rounded" :class="error ? 'text-error' : ''">
      {{ error || (uploading ? 'uploading…' : 'click to upload weekly timetable image — pinned as-is, no parsing') }}
    </span>
    <input ref="fileInput" type="file" accept="image/png,image/jpeg,image/webp" class="hidden" @change="onFileChange" />
  </div>
</template>
