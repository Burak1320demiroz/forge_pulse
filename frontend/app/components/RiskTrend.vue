<script setup lang="ts">
import type { TrendPoint } from '~/types/api'

// Son 48 saatin risk skoru: tek seri, uyarı eşiği referans çizgisi, geçmiş duruş işaretleri.
const props = defineProps<{ points: TrendPoint[] }>()

const W = 440
const H = 170
const pad = { l: 30, r: 12, t: 12, b: 24 }
const iw = W - pad.l - pad.r
const ih = H - pad.t - pad.b

const x = (i: number) => pad.l + (props.points.length <= 1 ? 0 : (i / (props.points.length - 1)) * iw)
const y = (v: number) => pad.t + ih - (v / 100) * ih

const path = computed(() => props.points.map((p, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(p.score).toFixed(1)}`).join(''))
const stops = computed(() => props.points.map((p, i) => ({ ...p, i })).filter(p => p.stop))
const ticks = computed(() => props.points.map((p, i) => ({ ...p, i })).filter(p => new Date(p.ts).getHours() % 12 === 0))

const active = ref<number | null>(null)
const svg = useTemplateRef<SVGSVGElement>('svg')

function onMove(e: PointerEvent) {
  const r = svg.value!.getBoundingClientRect()
  const px = ((e.clientX - r.left) / r.width) * W
  const i = Math.round(((px - pad.l) / iw) * (props.points.length - 1))
  active.value = Math.min(Math.max(i, 0), props.points.length - 1)
}
function onKey(e: KeyboardEvent) {
  const last = props.points.length - 1
  if (e.key === 'ArrowLeft') active.value = Math.max((active.value ?? last) - 1, 0)
  else if (e.key === 'ArrowRight') active.value = Math.min((active.value ?? last) + 1, last)
  else return
  e.preventDefault()
}
const tip = computed(() => {
  if (active.value == null) return null
  const p = props.points[active.value]!
  return { p, left: `${(x(active.value) / W) * 100}%` }
})
</script>

<template>
  <figure class="relative">
    <svg
      ref="svg"
      :viewBox="`0 0 ${W} ${H}`"
      class="w-full touch-none select-none focus-visible:outline-2 focus-visible:outline-primary"
      role="img"
      tabindex="0"
      :aria-label="`Son 48 saatin risk skoru. Şu an ${points.at(-1)?.score ?? '—'}. Ok tuşlarıyla saatler arasında gezinin.`"
      @pointermove="onMove"
      @pointerleave="active = null"
      @keydown="onKey"
      @blur="active = null"
    >
      <g class="text-dimmed" fill="currentColor" font-size="12">
        <template v-for="v in [0, 50, 100]" :key="v">
          <line :x1="pad.l" :x2="W - pad.r" :y1="y(v)" :y2="y(v)" stroke="var(--ui-border)" :stroke-dasharray="v === 50 ? '4 4' : undefined" :stroke-width="v === 50 ? 1.5 : 1" />
          <text :x="pad.l - 6" :y="y(v) + 4" text-anchor="end">{{ v }}</text>
        </template>
        <text :x="W - pad.r" :y="y(50) + 14" text-anchor="end">uyarı eşiği</text>
        <text v-for="t in ticks" :key="t.h" :x="x(t.i)" :y="H - 6" text-anchor="middle">{{ fmtTime(t.ts) }}</text>
      </g>
      <g v-for="s in stops" :key="`s${s.h}`">
        <line :x1="x(s.i)" :x2="x(s.i)" :y1="pad.t" :y2="pad.t + ih" stroke="var(--ui-text-muted)" stroke-width="1" />
        <text :x="x(s.i) + 4" :y="pad.t + 10" font-size="12" fill="var(--ui-text-muted)">duruş</text>
      </g>
      <path :d="path" fill="none" stroke="var(--chart-1)" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" />
      <circle v-if="points.length" :cx="x(points.length - 1)" :cy="y(points.at(-1)!.score)" r="4.5" fill="var(--chart-1)" stroke="var(--ui-bg)" stroke-width="2" />
      <g v-if="tip">
        <line :x1="x(active!)" :x2="x(active!)" :y1="pad.t" :y2="pad.t + ih" stroke="var(--ui-text-muted)" stroke-width="1" />
        <circle :cx="x(active!)" :cy="y(tip.p.score)" r="4.5" fill="var(--chart-1)" stroke="var(--ui-bg)" stroke-width="2" />
      </g>
    </svg>
    <div
      v-if="tip"
      class="pointer-events-none absolute top-0 -translate-x-1/2 rounded-md border border-default bg-default px-2.5 py-1.5 text-xs shadow-sm"
      :style="{ left: tip.left }"
    >
      <p class="text-sm font-bold text-highlighted">
        {{ tip.p.score }}
      </p>
      <p class="text-muted">
        {{ fmtDateTime(tip.p.ts) }}
      </p>
    </div>
    <figcaption class="sr-only">
      Risk skoru zaman serisi; 50 üzeri uyarı.
    </figcaption>
  </figure>
</template>
