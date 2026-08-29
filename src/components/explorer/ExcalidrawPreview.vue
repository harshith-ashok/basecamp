<script setup lang="ts">
import { computed } from 'vue'

interface ExcalidrawElement {
  id: string
  type: string
  x: number
  y: number
  width: number
  height: number
  strokeColor: string
  backgroundColor: string
  strokeWidth: number
  opacity: number
  points?: [number, number][]
  text?: string
  fontSize?: number
  isDeleted?: boolean
}

const props = defineProps<{
  elements: ExcalidrawElement[]
}>()

// Static thumbnail only (see CLAUDE.md tech-stack note): vector shapes are
// drawn from the scene JSON directly; embedded raster images are shown as a
// placeholder rather than fetched, to keep this a lightweight preview and
// not a live editor.
const visible = computed(() => props.elements.filter((el) => !el.isDeleted))

const viewBox = computed(() => {
  if (visible.value.length === 0) return '0 0 100 100'
  const xs = visible.value.flatMap((el) => [el.x, el.x + el.width])
  const ys = visible.value.flatMap((el) => [el.y, el.y + el.height])
  const minX = Math.min(...xs) - 20
  const minY = Math.min(...ys) - 20
  const w = Math.max(...xs) - minX + 40
  const h = Math.max(...ys) - minY + 40
  return `${minX} ${minY} ${w} ${h}`
})

function polylinePoints(el: ExcalidrawElement): string {
  if (!el.points) return ''
  return el.points.map(([px, py]) => `${el.x + px},${el.y + py}`).join(' ')
}
</script>

<template>
  <svg :viewBox="viewBox" class="w-full h-auto max-h-[70vh] bg-bg-well rounded border border-border">
    <g v-for="el in visible" :key="el.id" :opacity="el.opacity / 100">
      <rect
        v-if="el.type === 'rectangle'"
        :x="el.x"
        :y="el.y"
        :width="el.width"
        :height="el.height"
        :stroke="el.strokeColor === 'transparent' ? 'none' : el.strokeColor"
        :fill="el.backgroundColor === 'transparent' ? 'none' : el.backgroundColor"
        :stroke-width="el.strokeWidth"
      />
      <ellipse
        v-else-if="el.type === 'ellipse'"
        :cx="el.x + el.width / 2"
        :cy="el.y + el.height / 2"
        :rx="el.width / 2"
        :ry="el.height / 2"
        :stroke="el.strokeColor === 'transparent' ? 'none' : el.strokeColor"
        :fill="el.backgroundColor === 'transparent' ? 'none' : el.backgroundColor"
        :stroke-width="el.strokeWidth"
      />
      <polygon
        v-else-if="el.type === 'diamond'"
        :points="`${el.x + el.width / 2},${el.y} ${el.x + el.width},${el.y + el.height / 2} ${el.x + el.width / 2},${el.y + el.height} ${el.x},${el.y + el.height / 2}`"
        :stroke="el.strokeColor === 'transparent' ? 'none' : el.strokeColor"
        :fill="el.backgroundColor === 'transparent' ? 'none' : el.backgroundColor"
        :stroke-width="el.strokeWidth"
      />
      <polyline
        v-else-if="['line', 'arrow', 'freedraw'].includes(el.type)"
        :points="polylinePoints(el)"
        fill="none"
        :stroke="el.strokeColor === 'transparent' ? 'none' : el.strokeColor"
        :stroke-width="el.strokeWidth"
        stroke-linecap="round"
        stroke-linejoin="round"
      />
      <text
        v-else-if="el.type === 'text'"
        :x="el.x"
        :y="el.y + (el.fontSize ?? 20)"
        :font-size="el.fontSize ?? 20"
        :fill="el.strokeColor"
        font-family="var(--font-mono)"
      >
        {{ el.text }}
      </text>
      <g v-else-if="el.type === 'image'">
        <rect :x="el.x" :y="el.y" :width="el.width" :height="el.height" fill="none" stroke-dasharray="4 3" :stroke="'var(--color-border-strong)'" />
        <text :x="el.x + el.width / 2" :y="el.y + el.height / 2" text-anchor="middle" font-size="12" fill="var(--color-text-faint)">image</text>
      </g>
    </g>
  </svg>
</template>
