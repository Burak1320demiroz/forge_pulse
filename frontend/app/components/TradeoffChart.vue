<script setup lang="ts">
// Yakalama oranı ↔ yanlış alarm: model ile klasik eşik alarmını aynı yanlış alarm düzeyinde kıyaslar.
const props = defineProps<{
  model: { capture: number, fa: number }[]
  baseline: { capture: number, fa: number }[]
  targetCapture: number
  targetFa: number
}>()

const W = 560
const H = 300
const pad = { l: 44, r: 16, t: 16, b: 40 }
const iw = W - pad.l - pad.r
const ih = H - pad.t - pad.b
const XMAX = 1.5

const x = (fa: number) => pad.l + (Math.min(fa, XMAX) / XMAX) * iw
const y = (c: number) => pad.t + ih - c * ih

// Her yanlış alarm düzeyinde ulaşılabilen en iyi yakalama (kademeli sınır eğrisi)
function frontier(pts: { capture: number, fa: number }[]) {
  const s = [...pts].filter(p => p.fa <= XMAX).sort((a, b) => a.fa - b.fa)
  const out: { capture: number, fa: number }[] = []
  let best = 0
  for (const p of s) {
    if (p.capture >= best) {
      best = p.capture
      out.push(p)
    }
  }
  return out
}
const series = computed(() => [
  { key: 'model', label: 'Model (LightGBM)', color: 'var(--chart-1)', dash: undefined, pts: frontier(props.model) },
  { key: 'baz', label: 'Eşik alarmı (baz)', color: 'var(--chart-2)', dash: '6 4', pts: frontier(props.baseline) }
])
const d = (pts: { capture: number, fa: number }[]) =>
  pts.map((p, i) => `${i ? 'L' : 'M'}${x(p.fa).toFixed(1)},${y(p.capture).toFixed(1)}`).join('')

const hover = ref<number | null>(null) // fa değeri
const svg = useTemplateRef<SVGSVGElement>('svg')
function onMove(e: PointerEvent) {
  const r = svg.value!.getBoundingClientRect()
  const px = ((e.clientX - r.left) / r.width) * W
  hover.value = Math.min(Math.max(((px - pad.l) / iw) * XMAX, 0), XMAX)
}
const at = (pts: { capture: number, fa: number }[], fa: number) =>
  pts.filter(p => p.fa <= fa).reduce((m, p) => Math.max(m, p.capture), 0)
const readout = computed(() => hover.value == null
  ? null
  : { fa: hover.value, rows: series.value.map(s => ({ ...s, v: at(s.pts, hover.value!) })) })
</script>

<template>
  <figure>
    <div class="mb-3 flex flex-wrap gap-4 text-sm" aria-hidden="true">
      <span v-for="s in series" :key="s.key" class="inline-flex items-center gap-2 text-toned">
        <svg width="22" height="4" aria-hidden="true"><line x1="0" x2="22" y1="2" y2="2" :stroke="s.color" stroke-width="2" :stroke-dasharray="s.dash" /></svg>{{ s.label }}
      </span>
    </div>
    <div class="relative">
      <svg
        ref="svg"
        :viewBox="`0 0 ${W} ${H}`"
        class="w-full touch-none select-none"
        role="img"
        aria-label="Yanlış alarm oranına göre duruş yakalama oranı; model ve eşik alarmı"
        @pointermove="onMove"
        @pointerleave="hover = null"
      >
        <g fill="var(--ui-text-dimmed)" font-size="11">
          <template v-for="c in [0, 0.25, 0.5, 0.75, 1]" :key="c">
            <line :x1="pad.l" :x2="W - pad.r" :y1="y(c)" :y2="y(c)" stroke="var(--ui-border-muted)" />
            <text :x="pad.l - 8" :y="y(c) + 4" text-anchor="end">%{{ c * 100 }}</text>
          </template>
          <text v-for="f in [0, 0.5, 1, 1.5]" :key="f" :x="x(f)" :y="H - 22" text-anchor="middle">{{ String(f).replace('.', ',') }}</text>
          <text :x="pad.l + iw / 2" :y="H - 4" text-anchor="middle">Yanlış alarm (makine başına haftada)</text>
        </g>
        <!-- Hedef bölgesi: yakalama ≥ %70 ve yanlış alarm ≤ 1 -->
        <rect :x="pad.l" :y="y(1)" :width="x(targetFa) - pad.l" :height="y(targetCapture) - y(1)" fill="var(--ui-bg-muted)" />
        <text :x="pad.l + 6" :y="y(1) + 14" font-size="11" fill="var(--ui-text-muted)">hedef bölgesi</text>
        <path v-for="s in series" :key="s.key" :d="d(s.pts)" fill="none" :stroke="s.color" :stroke-dasharray="s.dash" stroke-width="2" stroke-linejoin="round" />
        <g v-if="readout">
          <line :x1="x(readout.fa)" :x2="x(readout.fa)" :y1="pad.t" :y2="pad.t + ih" stroke="var(--ui-text-muted)" />
          <circle v-for="r in readout.rows" :key="r.key" :cx="x(readout.fa)" :cy="y(r.v)" r="4.5" :fill="r.color" stroke="var(--ui-bg)" stroke-width="2" />
        </g>
      </svg>
      <div
        v-if="readout"
        class="pointer-events-none absolute top-2 rounded-md border border-default bg-default px-3 py-2 text-xs shadow-sm"
        :style="{ left: `${Math.min((x(readout.fa) / W) * 100 + 2, 62)}%` }"
      >
        <p class="mb-1 text-muted">
          Haftada {{ num(readout.fa, 2) }} yanlış alarmda
        </p>
        <p v-for="r in readout.rows" :key="r.key" class="flex items-center gap-2">
          <span class="inline-block h-0.5 w-3 rounded" :style="{ background: r.color }" />
          <strong class="text-highlighted">{{ pct(r.v) }}</strong>
          <span class="text-muted">{{ r.label }}</span>
        </p>
      </div>
    </div>
  </figure>
</template>
