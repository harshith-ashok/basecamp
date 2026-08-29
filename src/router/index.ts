import { createRouter, createWebHistory } from 'vue-router'
import type { Component } from 'vue'
import { NAV_ITEMS } from '../nav'
import DashboardView from '../views/DashboardView.vue'
import ExplorerView from '../views/ExplorerView.vue'
import EisenhowerView from '../views/EisenhowerView.vue'
import HabitsView from '../views/HabitsView.vue'
import DumpView from '../views/DumpView.vue'
import QuizView from '../views/QuizView.vue'
import CalendarView from '../views/CalendarView.vue'
import SettingsView from '../views/SettingsView.vue'
import CanvasView from '../views/CanvasView.vue'
import ComingSoonView from '../views/ComingSoonView.vue'

const LIVE_PAGES: Record<string, Component> = {
  dashboard: DashboardView,
  explorer: ExplorerView,
  eisenhower: EisenhowerView,
  habits: HabitsView,
  dump: DumpView,
  quiz: QuizView,
  calendar: CalendarView,
  settings: SettingsView,
  canvas: CanvasView,
}

export const router = createRouter({
  history: createWebHistory(),
  routes: NAV_ITEMS.map((item) => ({
    path: item.path,
    name: item.id,
    component: LIVE_PAGES[item.id] ?? ComingSoonView,
    props: item.id in LIVE_PAGES ? false : { navId: item.id },
  })),
})
