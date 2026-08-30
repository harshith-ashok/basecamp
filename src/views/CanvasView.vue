<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'
import { Pencil, Minus, Square, Circle, Eraser, Undo2, Trash2, ExternalLink } from '@lucide/vue'

type Tool = 'pen' | 'line' | 'rect' | 'ellipse' | 'eraser'

interface StrokeStroke {
  tool: 'pen' | 'line'
  color: string
  weight: number
  points: [number, number][]
}
interface ShapeStroke {
  tool: 'rect' | 'ellipse'
  color: string
  weight: number
  x: number
  y: number
  width: number
  height: number
}
type Stroke = StrokeStroke | ShapeStroke

const COLORS = ['#201F1A', '#2A5DB0', '#AE3B34', '#A8710F', '#2E7D4F']

const canvasEl = ref<HTMLCanvasElement | null>(null)
const wrapEl = ref<HTMLDivElement | null>(null)
let ctx: CanvasRenderingContext2D | null = null

const tool = ref<Tool>('pen')
const color = ref(COLORS[0])
const weight = ref(2)
const strokes = ref<Stroke[]>([])

let drawing = false
let currentPoints: [number, number][] = []
let shapeStart = { x: 0, y: 0 }
let shapeCurrent = { x: 0, y: 0 }

function resizeCanvas() {
  const canvas = canvasEl.value
  const wrap = wrapEl.value
  if (!canvas || !wrap) return
  const rect = wrap.getBoundingClientRect()
  canvas.width = rect.width
  canvas.height = rect.height
  redraw()
}

function drawStroke(s: Stroke) {
  if (!ctx) return
  ctx.strokeStyle = s.color
  ctx.lineWidth = s.weight
  ctx.lineCap = 'round'
  ctx.lineJoin = 'round'
  if (s.tool === 'pen' || s.tool === 'line') {
    if (s.points.length < 2) return
    ctx.beginPath()
    ctx.moveTo(s.points[0][0], s.points[0][1])
    for (const [x, y] of s.points.slice(1)) ctx.lineTo(x, y)
    ctx.stroke()
  } else if (s.tool === 'rect') {
    ctx.strokeRect(s.x, s.y, s.width, s.height)
  } else if (s.tool === 'ellipse') {
    ctx.beginPath()
    ctx.ellipse(s.x + s.width / 2, s.y + s.height / 2, Math.abs(s.width) / 2, Math.abs(s.height) / 2, 0, 0, Math.PI * 2)
    ctx.stroke()
  }
}

function redraw() {
  if (!ctx || !canvasEl.value) return
  ctx.clearRect(0, 0, canvasEl.value.width, canvasEl.value.height)
  for (const s of strokes.value) drawStroke(s)
}

function pos(e: MouseEvent | TouchEvent): [number, number] {
  const canvas = canvasEl.value!
  const rect = canvas.getBoundingClientRect()
  const p = 'touches' in e ? e.touches[0] : e
  return [p.clientX - rect.left, p.clientY - rect.top]
}

function eraseNear(x: number, y: number) {
  const radius = 14
  strokes.value = strokes.value.filter((s) => {
    if ('points' in s) {
      return !s.points.some(([px, py]) => Math.hypot(px - x, py - y) < radius)
    }
    return !(x >= s.x - radius && x <= s.x + s.width + radius && y >= s.y - radius && y <= s.y + s.height + radius)
  })
  redraw()
}

function onDown(e: MouseEvent | TouchEvent) {
  e.preventDefault()
  const [x, y] = pos(e)
  drawing = true
  if (tool.value === 'pen' || tool.value === 'line') {
    currentPoints = [[x, y]]
  } else if (tool.value === 'rect' || tool.value === 'ellipse') {
    shapeStart = { x, y }
    shapeCurrent = { x, y }
  } else if (tool.value === 'eraser') {
    eraseNear(x, y)
  }
}

function onMove(e: MouseEvent | TouchEvent) {
  if (!drawing) return
  e.preventDefault()
  const [x, y] = pos(e)
  if (tool.value === 'pen') {
    currentPoints.push([x, y])
    redraw()
    drawStroke({ tool: 'pen', color: color.value, weight: weight.value, points: currentPoints })
  } else if (tool.value === 'line') {
    currentPoints = [currentPoints[0], [x, y]]
    redraw()
    drawStroke({ tool: 'line', color: color.value, weight: weight.value, points: currentPoints })
  } else if (tool.value === 'rect' || tool.value === 'ellipse') {
    shapeCurrent = { x, y }
    redraw()
    drawStroke({
      tool: tool.value,
      color: color.value,
      weight: weight.value,
      x: shapeStart.x,
      y: shapeStart.y,
      width: shapeCurrent.x - shapeStart.x,
      height: shapeCurrent.y - shapeStart.y,
    })
  } else if (tool.value === 'eraser') {
    eraseNear(x, y)
  }
}

function onUp() {
  if (!drawing) return
  drawing = false
  if (tool.value === 'pen' || tool.value === 'line') {
    if (currentPoints.length >= 2) {
      strokes.value.push({ tool: tool.value, color: color.value, weight: weight.value, points: currentPoints })
    }
  } else if (tool.value === 'rect' || tool.value === 'ellipse') {
    if (Math.abs(shapeCurrent.x - shapeStart.x) > 2 || Math.abs(shapeCurrent.y - shapeStart.y) > 2) {
      strokes.value.push({
        tool: tool.value,
        color: color.value,
        weight: weight.value,
        x: shapeStart.x,
        y: shapeStart.y,
        width: shapeCurrent.x - shapeStart.x,
        height: shapeCurrent.y - shapeStart.y,
      })
    }
  }
  redraw()
}

function undo() {
  strokes.value.pop()
  redraw()
}
function clearAll() {
  strokes.value = []
  redraw()
}

onMounted(() => {
  ctx = canvasEl.value!.getContext('2d')
  resizeCanvas()
  window.addEventListener('resize', resizeCanvas)
})
onUnmounted(() => window.removeEventListener('resize', resizeCanvas))

// --- save to vault ---
const name = ref(`canvas/sketch-${new Date().toISOString().slice(0, 10)}`)
const saving = ref(false)
const error = ref<string | null>(null)
const savedPath = ref<string | null>(null)

async function save() {
  error.value = null
  savedPath.value = null
  if (strokes.value.length === 0) {
    error.value = 'Nothing drawn yet.'
    return
  }
  saving.value = true
  try {
    const res = await fetch('/api/canvas/save', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: name.value, strokes: strokes.value }),
    })
    if (!res.ok) {
      const body = await res.json().catch(() => ({}))
      throw new Error(body.detail || `Save failed (${res.status})`)
    }
    const data = await res.json()
    savedPath.value = data.vault_path
  } catch (e) {
    error.value = e instanceof Error ? e.message : String(e)
  } finally {
    saving.value = false
  }
}

async function openInObsidian() {
  if (!savedPath.value) return
  await fetch(`/api/vault/open?path=${encodeURIComponent(savedPath.value)}`, { method: 'POST' })
}

const TOOLS: { id: Tool; icon: typeof Pencil; label: string }[] = [
  { id: 'pen', icon: Pencil, label: 'Pen' },
  { id: 'line', icon: Minus, label: 'Line' },
  { id: 'rect', icon: Square, label: 'Rectangle' },
  { id: 'ellipse', icon: Circle, label: 'Ellipse' },
  { id: 'eraser', icon: Eraser, label: 'Eraser' },
]
</script>

<template>
  <div class="flex-1 flex flex-col min-h-0">
    <div class="flex items-center gap-2.5 px-5 py-2.5 border-b border-border bg-bg-card">
      <span class="text-text-dim text-xs">untitled —</span>
      <input v-model="name" type="text" class="bg-bg-well border border-border rounded px-2 py-1 text-xs w-56" />
      <button class="bg-text text-bg-card rounded px-3.5 py-1.5 text-xs font-semibold disabled:opacity-50" :disabled="saving" @click="save">
        {{ saving ? 'Saving…' : 'Save to vault' }}
      </button>
      <span v-if="error" class="text-error text-[11px]">{{ error }}</span>
      <template v-if="savedPath">
        <span class="text-ok text-[11px]">Saved to <code class="bg-ok-bg px-1 rounded">{{ savedPath }}</code></span>
        <button class="text-info text-[11px] flex items-center gap-1 hover:underline" @click="openInObsidian">
          <ExternalLink :size="10" /> Open in Obsidian
        </button>
      </template>
    </div>

    <div class="flex items-center gap-2.5 px-5 py-2 border-b border-border bg-bg-card flex-wrap">
      <div class="flex gap-1 pr-2.5 border-r border-border">
        <button
          v-for="t in TOOLS"
          :key="t.id"
          class="w-7 h-7 rounded border flex items-center justify-center"
          :class="tool === t.id ? 'bg-info-bg text-info border-info' : 'bg-bg-well text-text-dim border-border hover:bg-border'"
          :title="t.label"
          @click="tool = t.id"
        >
          <component :is="t.icon" :size="14" />
        </button>
      </div>
      <div class="flex gap-1.5 pr-2.5 border-r border-border">
        <button
          v-for="c in COLORS"
          :key="c"
          class="w-5 h-5 rounded-full border-2"
          :style="{ background: c, borderColor: color === c ? 'var(--color-text)' : 'transparent' }"
          @click="color = c"
        />
      </div>
      <div class="flex items-center gap-2 pr-2.5 border-r border-border text-[11px] text-text-faint">
        weight
        <input v-model.number="weight" type="range" min="1" max="10" class="w-20" />
      </div>
      <div class="flex gap-1">
        <button class="w-7 h-7 rounded border bg-bg-well text-text-dim border-border hover:bg-border flex items-center justify-center" title="Undo" @click="undo">
          <Undo2 :size="14" />
        </button>
        <button class="w-7 h-7 rounded border bg-bg-well text-text-dim border-border hover:bg-border flex items-center justify-center" title="Clear" @click="clearAll">
          <Trash2 :size="14" />
        </button>
      </div>
    </div>

    <div ref="wrapEl" class="flex-1 relative overflow-hidden bg-bg-card">
      <canvas
        ref="canvasEl"
        class="absolute inset-0 cursor-crosshair touch-none"
        @mousedown="onDown"
        @mousemove="onMove"
        @mouseup="onUp"
        @mouseleave="onUp"
        @touchstart="onDown"
        @touchmove="onMove"
        @touchend="onUp"
      />
    </div>
  </div>
</template>
