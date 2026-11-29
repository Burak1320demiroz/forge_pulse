<script setup lang="ts">
const api = useApi()
const { clock } = useSimClock()

const { data: fleet, status, error, refresh } = useAsyncData('fleet', () => api.fleet(), {
  watch: [() => clock.value?.h]
})

const top = computed(() => (fleet.value ?? []).slice(0, 5))
const rest = computed(() => (fleet.value ?? []).slice(5))
const counts = computed(() => {
  const c = { kritik: 0, yuksek: 0 }
  for (const m of fleet.value ?? []) if (m.band.key === 'kritik' || m.band.key === 'yuksek') c[m.band.key]++
  return c
})
const summary = computed(() => {
  const { kritik, yuksek } = counts.value
  if (!kritik && !yuksek) return 'Uyarı eşiğini aşan makine yok.'
  return [kritik && `${kritik} makine kritik`, yuksek && `${yuksek} makine yüksek riskte`].filter(Boolean).join(', ') + '.'
})
</script>

<template>
  <div class="mx-auto max-w-2xl">
    <section class="mb-4">
      <p v-if="clock" class="text-sm font-medium text-muted sm:hidden">
        {{ fmtDateTime(clock.ts) }} · {{ clock.shift }}
      </p>
      <h1 class="font-condensed text-3xl font-bold text-highlighted">
        Önümüzdeki {{ clock?.horizon_h ?? 8 }} saat
      </h1>
      <p class="text-lg text-toned">
        {{ summary }}
        <span class="text-muted">En riskli makine en üstte.</span>
      </p>
    </section>

    <UAlert
      v-if="error"
      color="error"
      variant="subtle"
      icon="i-lucide-plug-zap"
      title="Sunucuya bağlanılamadı"
      description="Backend çalışıyor mu? Proje kökünde: uv run fastapi dev"
      :actions="[{ label: 'Tekrar dene', onClick: () => refresh() }]"
    />

    <ol class="space-y-3" :class="{ 'opacity-60': status === 'pending' && fleet }" aria-label="En riskli 5 makine">
      <li v-for="m in top" :key="m.machine_id">
        <MachineCard :machine="m" />
      </li>
    </ol>

    <UCollapsible v-if="rest.length" class="mt-6">
      <UButton
        color="neutral"
        variant="outline"
        size="xl"
        block
        trailing-icon="i-lucide-chevron-down"
        :label="`Diğer ${rest.length} makine`"
        :ui="{ trailingIcon: 'group-data-[state=open]:rotate-180 transition-transform' }"
        class="group"
      />
      <template #content>
        <ul class="mt-2 divide-y divide-default rounded-lg border border-default">
          <li v-for="m in rest" :key="m.machine_id">
            <NuxtLink :to="`/makine/${m.machine_id}`" class="flex min-h-14 items-center gap-3 px-3 py-2 hover:bg-muted">
              <RiskPlate :score="m.score" :band="m.band" size="sm" />
              <span class="flex-1">
                <span class="block font-semibold text-highlighted">{{ m.type_label }}</span>
                <span class="text-sm text-muted">{{ m.line }} · {{ m.machine_id }}</span>
              </span>
              <span v-if="m.status !== 'calisiyor'" class="text-sm text-muted">{{ STATUS_LABEL[m.status] }}</span>
            </NuxtLink>
          </li>
        </ul>
      </template>
    </UCollapsible>
  </div>
</template>
