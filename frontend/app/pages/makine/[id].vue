<script setup lang="ts">
import type { RejectReason } from '~/types/api'

const route = useRoute()
const id = computed(() => String(route.params.id))
const api = useApi()
const toast = useToast()
const { clock } = useSimClock()

const { data: m, error, refresh } = useAsyncData(() => `machine-${id.value}`, () => api.machine(id.value), {
  watch: [() => clock.value?.h]
})
const { data: trend } = useAsyncData(() => `trend-${id.value}`, () => api.trend(id.value), {
  watch: [() => clock.value?.h]
})

const isAlert = computed(() => m.value?.alert_id != null)
const canDecide = computed(() => isAlert.value && !m.value?.decision)

// Gürültülü saha: kritik uyarıda titreşim
watch(() => m.value?.band.key, (k) => {
  if (k === 'kritik' && typeof navigator !== 'undefined' && 'vibrate' in navigator) navigator.vibrate([180, 80, 180])
}, { immediate: true })

// ── Sesli okuma (gürültüde ekrana bakamayan kullanıcı için) ──
const speaking = ref(false)
function speak() {
  if (!m.value || !('speechSynthesis' in window)) return
  if (speaking.value) {
    window.speechSynthesis.cancel()
    speaking.value = false
    return
  }
  const u = new SpeechSynthesisUtterance(
    `${m.value.name}. Risk ${m.value.score}, ${m.value.band.label.toLocaleLowerCase('tr')}. ${m.value.narrative}`
  )
  u.lang = 'tr-TR'
  u.onend = () => (speaking.value = false)
  speaking.value = true
  window.speechSynthesis.speak(u)
}
onBeforeUnmount(() => typeof window !== 'undefined' && window.speechSynthesis?.cancel())

// ── Karar ──
const busy = ref(false)
const rejectOpen = ref(false)
const REJECT_OPTIONS: { key: RejectReason, label: string, icon: string }[] = [
  { key: 'sorun_yok', label: 'Makine kontrol edildi, sorun yok', icon: 'i-lucide-shield-check' },
  { key: 'bakim_planli', label: 'Planlı bakım zaten yakın', icon: 'i-lucide-calendar-clock' },
  { key: 'neden_mantiksiz', label: 'Gösterilen neden mantıksız', icon: 'i-lucide-circle-help' }
]

async function decide(action: 'onay' | RejectReason) {
  if (!m.value?.alert_id) return
  busy.value = true
  try {
    const r = action === 'onay' ? await api.approve(m.value.alert_id) : await api.reject(m.value.alert_id, action)
    rejectOpen.value = false
    await navigateTo(`/sonuc/${r.alert_id}`)
  } catch {
    toast.add({ title: 'Karar kaydedilemedi', description: 'Bağlantıyı kontrol edip tekrar deneyin.', color: 'error', icon: 'i-lucide-wifi-off' })
  } finally {
    busy.value = false
  }
}

async function vote(sensible: boolean) {
  if (!m.value?.alert_id) return
  await api.vote(m.value.alert_id, sensible)
  m.value.vote = sensible
  toast.add({ title: 'Oyunuz kaydedildi', description: 'Açıklamaların kalitesini bu oylarla ölçüyoruz.', icon: 'i-lucide-check', duration: 2500 })
}
</script>

<template>
  <div class="mx-auto max-w-2xl">
    <UButton to="/" icon="i-lucide-arrow-left" variant="ghost" color="neutral" size="lg" label="Risk listesi" class="-ml-2 mb-2" />

    <UAlert v-if="error" color="error" variant="subtle" icon="i-lucide-plug-zap" title="Makine bilgisi alınamadı" :actions="[{ label: 'Tekrar dene', onClick: () => refresh() }]" />

    <template v-if="m">
      <!-- Başlık: skor levhası + makine -->
      <section class="flex items-center gap-4">
        <RiskPlate :score="m.score" :band="m.band" size="lg" />
        <div class="min-w-0">
          <h1 class="font-condensed text-3xl leading-tight font-bold text-highlighted">
            {{ m.type_label }}
          </h1>
          <p class="text-muted">
            {{ m.line }} · {{ m.machine_id }} · {{ STATUS_LABEL[m.status] }}
          </p>
          <p class="mt-2 text-toned">
            {{ m.clock.horizon_h }} saat içinde plansız duruş olasılığı
            <strong class="text-highlighted">{{ pct(m.probability) }}</strong>
          </p>
        </div>
      </section>

      <!-- Neden? -->
      <section class="mt-6" aria-labelledby="neden">
        <h2 id="neden" class="font-condensed text-2xl font-bold text-highlighted">
          Riski yükselten 3 neden
        </h2>
        <ol class="divide-y divide-default">
          <FactorRow v-for="(f, i) in m.factors" :key="f.feature" :factor="f" :rank="i + 1" />
        </ol>
      </section>

      <!-- Açıklama -->
      <section class="mt-4 rounded-lg bg-muted p-4" aria-labelledby="aciklama">
        <div class="mb-2 flex items-center justify-between gap-2">
          <h2 id="aciklama" class="font-semibold text-highlighted">
            Ne yapmalı?
          </h2>
          <UBadge color="neutral" variant="outline" size="sm" :icon="m.narrative_source === 'sablon' ? 'i-lucide-file-text' : 'i-lucide-sparkles'">
            {{ m.narrative_model ?? SOURCE_LABEL[m.narrative_source] }}
          </UBadge>
        </div>
        <p class="text-lg leading-relaxed text-default">
          {{ m.narrative }}
        </p>
        <p class="mt-3 flex items-center gap-2 text-toned">
          <UIcon name="i-lucide-wrench" class="size-5 shrink-0 text-primary" aria-hidden="true" />
          <span><strong class="text-highlighted">{{ m.action.task }}</strong> · <span class="whitespace-nowrap">{{ m.action.duration }}</span></span>
        </p>
        <div class="mt-4 flex flex-wrap items-center justify-between gap-3">
          <UButton :icon="speaking ? 'i-lucide-square' : 'i-lucide-volume-2'" :label="speaking ? 'Durdur' : 'Sesli oku'" color="neutral" variant="outline" size="xl" @click="speak" />
          <div v-if="isAlert" class="flex items-center gap-2" role="group" aria-label="Açıklama mantıklı mı?">
            <span class="text-sm text-muted">Mantıklı mı?</span>
            <UButton
              icon="i-lucide-thumbs-up"
              aria-label="Mantıklı"
              size="xl"
              :color="m.vote === true ? 'primary' : 'neutral'"
              :variant="m.vote === true ? 'solid' : 'outline'"
              @click="vote(true)"
            />
            <UButton
              icon="i-lucide-thumbs-down"
              aria-label="Mantıklı değil"
              size="xl"
              :color="m.vote === false ? 'primary' : 'neutral'"
              :variant="m.vote === false ? 'solid' : 'outline'"
              @click="vote(false)"
            />
          </div>
        </div>
      </section>

      <!-- Benzer geçmiş işler -->
      <section v-if="m.similar.length" class="mt-6" aria-labelledby="benzer">
        <h2 id="benzer" class="font-semibold text-highlighted">
          Bu makine tipinde benzer geçmiş işler (SAP)
        </h2>
        <ul class="mt-2 space-y-2">
          <li v-for="s in m.similar" :key="s.notif_no" class="flex items-start gap-3 text-sm">
            <UIcon name="i-lucide-history" class="mt-0.5 size-4 shrink-0 text-muted" aria-hidden="true" />
            <span>
              <span class="font-medium text-default">{{ s.short_text }}</span>
              <span class="block text-muted">{{ s.date }} · {{ s.downtime_min }} dk duruş · bildirim {{ s.notif_no }}</span>
            </span>
          </li>
        </ul>
      </section>

      <!-- Trend -->
      <section v-if="trend?.length" class="mt-6" aria-labelledby="trend">
        <h2 id="trend" class="font-semibold text-highlighted">
          Son 48 saatte risk skoru
        </h2>
        <RiskTrend :points="trend" class="mt-2" />
      </section>

      <!-- Şeffaflık: dil modeline ne gidiyor? -->
      <UCollapsible class="mt-6">
        <UButton color="neutral" variant="link" icon="i-lucide-shield" label="Dil modeline giden veri" class="px-0" />
        <template #content>
          <p class="mb-2 text-sm text-muted">
            Dış modele yalnızca bu anonim özet gider. Makine kimliği, hat, kişi bilgisi ve ham sensör verisi gönderilmez.
          </p>
          <pre class="overflow-x-auto rounded-md bg-muted p-3 text-xs text-toned">{{ JSON.stringify(m.llm_payload, null, 2) }}</pre>
        </template>
      </UCollapsible>

      <!-- Karar çubuğu: eldivenle kullanılabilir 64px düğmeler -->
      <div class="fixed inset-x-0 bottom-0 z-20 border-t border-default bg-default/95 px-4 pt-3 pb-[max(0.75rem,env(safe-area-inset-bottom))] backdrop-blur">
        <div class="mx-auto max-w-2xl">
          <p v-if="canDecide" class="mb-2 text-sm text-muted">
            Onay, SAP'de bakım bildirimi açar ve vardiya amirine haber verir.
          </p>
          <div v-if="canDecide" class="grid grid-cols-[2fr_3fr] gap-3">
            <UButton
              label="Reddet"
              icon="i-lucide-x"
              color="neutral"
              variant="outline"
              size="xl"
              block
              class="h-16 text-lg"
              :disabled="busy"
              @click="rejectOpen = true"
            />
            <UButton
              label="Onayla"
              icon="i-lucide-check"
              size="xl"
              block
              class="h-16 text-lg"
              :loading="busy"
              @click="decide('onay')"
            />
          </div>
          <div v-else-if="m.decision" class="flex min-h-16 items-center gap-3">
            <UIcon :name="m.decision.action === 'onay' ? 'i-lucide-circle-check' : 'i-lucide-circle-x'" class="size-7 text-primary" aria-hidden="true" />
            <p class="flex-1 text-toned">
              <template v-if="m.decision.action === 'onay'">
                Onaylandı · SAP bildirimi <strong class="text-highlighted">{{ m.decision.sap_notif_no }}</strong>
              </template>
              <template v-else>
                Reddedildi · {{ m.decision.reject_label }}
              </template>
            </p>
            <UButton :to="`/sonuc/${m.alert_id}`" label="Ayrıntı" variant="outline" color="neutral" size="xl" />
          </div>
          <p v-else class="flex min-h-16 items-center gap-2 text-toned">
            <UIcon name="i-lucide-info" class="size-5 shrink-0" aria-hidden="true" />
            Risk uyarı eşiğinin (50) altında; karar gerekmiyor.
          </p>
        </div>
      </div>

      <UDrawer v-model:open="rejectOpen" title="Neden reddediyorsunuz?" description="Ret nedeni modelin sonraki eğitimine geri bildirim olarak döner.">
        <template #body>
          <div class="grid gap-3 pb-4">
            <UButton
              v-for="o in REJECT_OPTIONS"
              :key="o.key"
              :label="o.label"
              :icon="o.icon"
              color="neutral"
              variant="outline"
              size="xl"
              block
              class="h-16 justify-start text-lg"
              :disabled="busy"
              @click="decide(o.key)"
            />
          </div>
        </template>
      </UDrawer>
    </template>
  </div>
</template>
