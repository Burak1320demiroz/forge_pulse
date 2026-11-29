<script setup lang="ts">
import type { Band } from '~/types/api'

// İş güvenliği levhası gibi: renk + ikon + metin + sayı birlikte. Renk tek başına anlam taşımaz.
const props = withDefaults(defineProps<{
  score: number
  band: Band
  size?: 'sm' | 'md' | 'lg'
}>(), { size: 'md' })

const sizes = {
  sm: { box: 'w-16 h-16', num: 'text-2xl', label: 'text-[10px] px-1', icon: 'size-3' },
  md: { box: 'w-22 h-22', num: 'text-4xl', label: 'text-xs px-1.5', icon: 'size-3.5' },
  lg: { box: 'w-32 h-32', num: 'text-7xl', label: 'text-sm px-2', icon: 'size-4' }
}
const s = computed(() => sizes[props.size])
</script>

<template>
  <div
    class="flex shrink-0 flex-col items-center justify-center gap-1 rounded-md border border-default bg-default"
    :class="s.box"
    role="img"
    :aria-label="`Risk skoru ${score} / 100, ${band.label}`"
  >
    <span class="font-condensed leading-none font-bold text-highlighted" :class="s.num">{{ score }}</span>
    <span class="flex items-center gap-0.5 rounded-sm py-0.5 font-semibold" :class="[s.label, `risk-${band.key}`]">
      <UIcon :name="band.icon" :class="s.icon" aria-hidden="true" />
      {{ band.label }}
    </span>
  </div>
</template>

<style scoped>
.risk-kritik { background: var(--risk-kritik); color: var(--risk-kritik-ink); }
.risk-yuksek { background: var(--risk-yuksek); color: var(--risk-yuksek-ink); }
.risk-izle { background: var(--risk-izle); color: var(--risk-izle-ink); }
.risk-normal { background: var(--risk-normal); color: var(--risk-normal-ink); }
</style>
