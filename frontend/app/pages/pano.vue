<script setup lang="ts">
import type { MachineRisk } from '~/types/api'

const api = useApi()
const { clock, advance, reset } = useSimClock()

const { data: fleet } = useAsyncData('pano-fleet', () => api.fleet(), { watch: [() => clock.value?.h] })
const { data: kpi } = useAsyncData('pano-kpi', () => api.kpi(), { watch: [() => clock.value?.h] })

const lines = computed(() => {
  const by: Record<string, MachineRisk[]> = {}
  for (const m of fleet.value ?? []) (by[m.line] ??= []).push(m)
  return Object.entries(by).sort(([a], [b]) => a.localeCompare(b, 'tr'))
    .map(([line, ms]) => ({ line, ms: ms.sort((a, b) => a.machine_id.localeCompare(b.machine_id)) }))
})

const bt = computed(() => kpi.value?.backtest)
const live = computed(() => kpi.value?.live)
const causes = computed(() => Object.entries(bt.value?.model.capture_by_cause ?? {})
  .sort(([, a], [, b]) => b - a))
const busy = ref(false)
async function step(fn: () => Promise<void>) {
  busy.value = true
  try { await fn() } finally { busy.value = false }
}
</script>

<template>
  <div class="space-y-8">
    <!-- Demo saati -->
    <section class="flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 class="font-condensed text-3xl font-bold text-highlighted">
          Filo panosu
        </h1>
        <p class="text-toned">
          20 makine · 4 hat · {{ clock ? fmtDateTime(clock.ts) : '' }} · {{ clock?.shift }}
        </p>
      </div>
      <div class="flex flex-wrap items-center gap-2" role="group" aria-label="Demo saati">
        <span class="mr-1 text-sm text-muted">Demo saati</span>
        <UButton icon="i-lucide-chevron-left" label="1 sa" color="neutral" variant="outline" :disabled="busy" @click="step(() => advance(-1))" />
        <UButton trailing-icon="i-lucide-chevron-right" label="1 sa" color="neutral" variant="outline" :disabled="busy" @click="step(() => advance(1))" />
        <UButton trailing-icon="i-lucide-chevrons-right" label="Sonraki vardiya" color="neutral" variant="outline" :disabled="busy" @click="step(() => advance(8))" />
        <UButton icon="i-lucide-rotate-ccw" label="Başa dön" color="neutral" variant="ghost" :disabled="busy" @click="step(reset)" />
      </div>
    </section>

    <!-- Filo ısı haritası -->
    <section aria-labelledby="filo">
      <h2 id="filo" class="sr-only">
        Hat ve makine bazında risk
      </h2>
      <div class="space-y-3">
        <div v-for="l in lines" :key="l.line" class="grid grid-cols-[4.5rem_repeat(5,minmax(0,1fr))] items-stretch gap-2">
          <p class="font-condensed self-center text-xl font-bold text-highlighted">
            {{ l.line }}
          </p>
          <NuxtLink
            v-for="m in l.ms"
            :key="m.machine_id"
            :to="`/makine/${m.machine_id}`"
            class="flex items-center gap-3 rounded-lg border border-default p-2 hover:border-accented hover:bg-muted"
          >
            <RiskPlate :score="m.score" :band="m.band" size="sm" />
            <span class="min-w-0 text-sm leading-tight">
              <span class="block truncate font-semibold text-highlighted">{{ m.type_label }}</span>
              <span class="text-muted">{{ m.machine_id }}</span>
              <span v-if="m.status !== 'calisiyor'" class="block truncate text-xs font-semibold text-toned">{{ STATUS_LABEL[m.status] }}</span>
              <span v-else-if="m.decision" class="block text-xs text-toned">{{ m.decision === 'onay' ? 'Onaylandı' : 'Reddedildi' }}</span>
            </span>
          </NuxtLink>
        </div>
      </div>
    </section>

    <!-- KPI: hedefe karşı -->
    <section v-if="bt && live && kpi" aria-labelledby="kpi">
      <div class="mb-3 flex flex-wrap items-baseline justify-between gap-2">
        <h2 id="kpi" class="font-condensed text-2xl font-bold text-highlighted">
          Başarı ölçütleri
        </h2>
        <UBadge color="neutral" variant="outline" icon="i-lucide-flask-conical">
          Geçmişe dönük test · sentetik veri · {{ bt.period }} · {{ bt.model.events }} duruş
        </UBadge>
      </div>
      <div class="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <KpiTile label="Duruşu 8 saat önceden yakalama" :value="pct(bt.model.capture_rate)" target="≥ %70" :met="bt.model.capture_rate >= 0.7" :note="`Öncül belirtisi olan duruşlarda ${pct(bt.model.capture_rate_predictable)} · medyan ${bt.model.median_lead_h} sa önce`" />
        <KpiTile label="Yanlış alarm (makine başına haftada)" :value="num(bt.model.false_alarm_per_machine_week, 2)" target="≤ 1" :met="bt.model.false_alarm_per_machine_week <= 1" />
        <KpiTile label="SHAP doğru nedeni buldu" :value="pct(bt.shap_cause.top3_correct_rate)" target="ilk 3 içinde" :met="null" :note="`İlk sırada ${pct(bt.shap_cause.top1_correct_rate)} · n=${bt.shap_cause.n} duruş`" />
        <KpiTile label="Uyarıdan karara (medyan)" :value="fmtSeconds(live.median_decision_s)" target="< 2 dk" :met="live.median_decision_s == null ? null : live.median_decision_s < 120" :note="`${live.decisions} karar · ${live.approved} onay · ${live.rejected} ret`" />
      </div>
    </section>

    <!-- Model ↔ eşik alarmı -->
    <section v-if="bt" class="grid gap-8 lg:grid-cols-[3fr_2fr]" aria-labelledby="kiyas">
      <div>
        <h2 id="kiyas" class="font-condensed text-2xl font-bold text-highlighted">
          Aynı yanlış alarmda daha çok duruş yakalanıyor
        </h2>
        <p class="mb-3 text-toned">
          Haftada makine başına 0,25 yanlış alarm düzeyinde yakalama oranı: model
          <strong class="text-highlighted">{{ pct(bt.capture_at_fa['0.25']?.model) }}</strong>,
          klasik eşik alarmı <strong class="text-highlighted">{{ pct(bt.capture_at_fa['0.25']?.baseline) }}</strong>.
        </p>
        <TradeoffChart :model="bt.tradeoff.model" :baseline="bt.tradeoff.baseline" :target-capture="0.7" :target-fa="1" />
      </div>
      <div>
        <h2 class="font-condensed text-2xl font-bold text-highlighted">
          Nedene göre yakalama
        </h2>
        <p class="mb-3 text-toned">
          Ani elektrik arızasının öncü belirtisi yok; model bunu bilerek kaçırır.
        </p>
        <ul class="space-y-2.5">
          <li v-for="[c, v] in causes" :key="c" class="grid grid-cols-[9rem_1fr_3rem] items-center gap-3 text-sm">
            <span class="text-toned">{{ CAUSE_LABEL[c] ?? c }}</span>
            <span class="h-3 overflow-hidden rounded-full bg-muted">
              <span class="block h-full rounded-full" :style="{ width: `${v * 100}%`, background: 'var(--chart-1)' }" />
            </span>
            <span class="text-right font-semibold text-highlighted">{{ pct(v) }}</span>
          </li>
        </ul>
        <div class="mt-6 rounded-lg bg-muted p-4 text-sm">
          <p class="font-semibold text-highlighted">
            Canlı geri bildirim
          </p>
          <p class="mt-1 text-toned">
            {{ live?.alerts ?? 0 }} uyarı · açıklamayı mantıklı bulma {{ pct(live?.sensible_rate) }} ({{ live?.votes ?? 0 }} oy, hedef ≥ %80)
          </p>
          <p v-for="(n, reason) in live?.reject_reasons" :key="reason" class="text-muted">
            Ret: {{ reason }} · {{ n }}
          </p>
        </div>
      </div>
    </section>

    <p class="text-sm text-muted">
      Rakamlar sentetik veride yapılan geçmişe dönük testtir ve gerçek performansı kanıtlamaz. Gerçek tesis verisiyle yapılacak test, pilotun ilk adımıdır.
    </p>
  </div>
</template>
