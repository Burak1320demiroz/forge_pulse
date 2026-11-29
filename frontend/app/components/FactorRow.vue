<script setup lang="ts">
import type { Factor } from '~/types/api'

defineProps<{ factor: Factor, rank: number }>()
</script>

<template>
  <li class="grid grid-cols-[2rem_1fr] gap-x-3 py-3">
    <span class="font-condensed row-span-3 text-3xl leading-none font-bold text-primary" aria-hidden="true">{{ rank }}</span>
    <p class="leading-snug font-semibold text-highlighted">
      {{ factor.label }}
    </p>
    <p class="text-sm text-muted">
      Şu an <strong class="font-semibold text-default">{{ factor.value_text }}</strong>
      <span class="text-dimmed"> · normal {{ factor.normal_text }}</span>
    </p>
    <div class="mt-2 flex items-center gap-2" :title="`Riski yükselten toplam etkideki payı: ${pct(factor.share)}`">
      <div class="h-2 flex-1 overflow-hidden rounded-full bg-muted">
        <div class="h-full rounded-full" :style="{ width: `${Math.max(factor.share * 100, 4)}%`, background: 'var(--chart-1)' }" />
      </div>
      <span class="w-24 text-right text-xs text-muted">etki payı {{ pct(factor.share) }}</span>
    </div>
  </li>
</template>
