import {
  LayoutGrid,
  FolderTree,
  Grid2x2,
  Pencil,
  HelpCircle,
  Inbox,
  Calendar,
  Flame,
  Settings,
  type LucideIcon,
} from '@lucide/vue'

export interface NavItem {
  id: string
  label: string
  path: string
  icon: LucideIcon
  /** Phase this page's real functionality ships in; undefined = already live. */
  phase?: number
}

export const NAV_ITEMS: NavItem[] = [
  { id: 'dashboard', label: 'dashboard', path: '/', icon: LayoutGrid },
  { id: 'explorer', label: 'vault explorer', path: '/explorer', icon: FolderTree, phase: 3 },
  { id: 'eisenhower', label: 'eisenhower.md', path: '/eisenhower', icon: Grid2x2, phase: 4 },
  { id: 'canvas', label: 'canvas', path: '/canvas', icon: Pencil, phase: 11 },
  { id: 'quiz', label: 'quiz ai', path: '/quiz', icon: HelpCircle, phase: 7 },
  { id: 'dump', label: 'dump space', path: '/dump', icon: Inbox, phase: 6 },
  { id: 'calendar', label: 'calendar.ics', path: '/calendar', icon: Calendar, phase: 8 },
  { id: 'habits', label: 'habits', path: '/habits', icon: Flame, phase: 5 },
  { id: 'settings', label: 'settings', path: '/settings', icon: Settings, phase: 9 },
]
