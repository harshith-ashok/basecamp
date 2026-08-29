<script setup lang="ts">
import { onMounted } from 'vue'
import Sidebar from './Sidebar.vue'
import Topbar from './Topbar.vue'
import { useSettingsStore } from '../../stores/settings'
import { useSubjectsStore } from '../../stores/subjects'

const settings = useSettingsStore()
const subjects = useSubjectsStore()
onMounted(() => {
  settings.fetchSettings()
  subjects.fetchSubjects()
})
</script>

<template>
  <div class="flex min-h-screen">
    <Sidebar />
    <div class="flex-1 min-w-0 flex flex-col">
      <Topbar />
      <RouterView />
    </div>
  </div>
</template>
