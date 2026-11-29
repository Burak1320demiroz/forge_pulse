<script setup lang="ts">
import type { MachineRisk } from '~/types/api'

const props = defineProps<{ machine: MachineRisk }>()

const trend = computed(() => {
  const d = props.machine.delta_4h
  if (d >= 5) return { icon: 'i-lucide-trending-up', text: `son 4 saatte +${d}` }
  if (d <= -5) return { icon: 'i-lucide-trending-down', text: `son 4 saatte ${d}` }
  return { icon: 'i-lucide-minus', text: 'sabit' }
})
</script>

<template>
  <NuxtLink
    :to="`/makine/${machine.machine_id}`"
    class="flex min-h-24 items-center gap-4 rounded-lg border border-default bg-default p-3 transition-colors hover:border-accented hover:bg-muted focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
  >
    <RiskPlate :score="machine.score" :band="machine.band" />
    <div class="min-w-0 flex-1">
      <p class="text-lg leading-tight font-semibold text-highlighted">
        {{ machine.type_label }}
      </p>
      <p class="text-sm text-muted">
        {{ machine.line }} · {{ machine.machine_id }}
      </p>
      <p v-if="machine.top_factor" class="mt-1 truncate text-sm text-toned">
        Ana neden: {{ (machine.top_factor.split(' (')[0] ?? '').toLocaleLowerCase('tr') }}
      </p>
      <div class="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted">
        <span class="inline-flex items-center gap-1">
          <UIcon :name="trend.icon" class="size-3.5" aria-hidden="true" />{{ trend.text }}
        </span>
        <span v-if="machine.status !== 'calisiyor'" class="inline-flex items-center gap-1 font-semibold text-toned">
          <UIcon name="i-lucide-circle-pause" class="size-3.5" aria-hidden="true" />{{ STATUS_LABEL[machine.status] }}
        </span>
        <UBadge v-if="machine.decision === 'onay'" color="success" variant="soft" size="sm" icon="i-lucide-check">
          Onaylandı
        </UBadge>
        <UBadge v-else-if="machine.decision === 'ret'" color="neutral" variant="soft" size="sm" icon="i-lucide-x">
          Reddedildi
        </UBadge>
      </div>
    </div>
    <UIcon name="i-lucide-chevron-right" class="size-6 shrink-0 text-dimmed" aria-hidden="true" />
  </NuxtLink>
</template>
