<script setup lang="ts">
// Hedefe karşı tek KPI. Hedef tutuyorsa ikon + metin söyler; renk tek başına anlam taşımaz.
defineProps<{
  label: string
  value: string
  target: string
  met: boolean | null
  note?: string
}>()
</script>

<template>
  <div class="rounded-lg border border-default p-4">
    <p class="text-sm text-muted">
      {{ label }}
    </p>
    <p class="font-condensed mt-1 text-4xl leading-none font-bold text-highlighted">
      {{ value }}
    </p>
    <p class="mt-2 flex items-center gap-1.5 text-sm" :class="met === false ? 'text-error' : 'text-toned'">
      <UIcon
        :name="met === null ? 'i-lucide-circle-dashed' : met ? 'i-lucide-circle-check' : 'i-lucide-circle-x'"
        class="size-4 shrink-0"
        :class="met ? 'text-success' : ''"
        aria-hidden="true"
      />
      <span>Hedef {{ target }}<template v-if="met !== null"> · {{ met ? 'tutuyor' : 'tutmuyor' }}</template></span>
    </p>
    <p v-if="note" class="mt-1 text-xs text-dimmed">
      {{ note }}
    </p>
  </div>
</template>
