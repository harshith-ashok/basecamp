<script setup lang="ts">
import { RouterLink, useRoute } from 'vue-router'
import { ChevronLeft, ChevronRight } from '@lucide/vue'
import { NAV_ITEMS } from '../../nav'
import { useLayoutStore } from '../../stores/layout'
import { useSettingsStore } from '../../stores/settings'

const layout = useLayoutStore()
const settings = useSettingsStore()
const route = useRoute()
</script>

<template>
  <div
    class="flex flex-col shrink-0 bg-bg-sidebar border-r border-border overflow-hidden transition-[width] duration-150"
    :class="layout.sidebarCollapsed ? 'w-12' : 'w-[200px]'"
  >
    <div class="flex items-center justify-between px-3.5 py-2.5 border-b border-border whitespace-nowrap">
      <div v-if="!layout.sidebarCollapsed" class="font-bold text-[13px] tracking-wide">
        vault<span class="text-text-faint font-normal">.dashboard</span>
      </div>
      <button
        class="w-5 h-5 shrink-0 grid place-items-center rounded border border-border-strong text-text-dim hover:bg-bg-well"
        title="Toggle sidebar"
        @click="layout.toggleSidebar"
      >
        <ChevronLeft v-if="!layout.sidebarCollapsed" :size="13" />
        <ChevronRight v-else :size="13" />
      </button>
    </div>

    <nav class="flex-1 overflow-y-auto p-2">
      <RouterLink
        v-for="item in NAV_ITEMS"
        :key="item.id"
        :to="item.path"
        class="flex items-center gap-2.5 px-2 py-1.5 mb-0.5 rounded text-text-dim no-underline whitespace-nowrap hover:bg-bg-well hover:text-text"
        :class="
          route.name === item.id
            ? 'bg-bg-card text-text border border-border [&_svg]:text-info'
            : 'border border-transparent'
        "
      >
        <component :is="item.icon" :size="14" class="shrink-0 text-text-faint" />
        <span v-if="!layout.sidebarCollapsed">{{ item.label }}</span>
      </RouterLink>
    </nav>

    <div v-if="!layout.sidebarCollapsed" class="px-3.5 py-3 border-t border-border text-text-faint text-[11px] whitespace-nowrap truncate">
      vault: /{{ settings.settings?.vault_folder_path || '(vault root)' }}
    </div>
  </div>
</template>
