<script setup lang="ts">
const route = useRoute()
const api = useApi()
const { data: r, error } = useAsyncData(() => `alert-${route.params.id}`, () => api.alert(Number(route.params.id)))
const approved = computed(() => r.value?.decision?.action === 'onay')
</script>

<template>
  <div class="mx-auto max-w-2xl">
    <UAlert v-if="error" color="error" variant="subtle" icon="i-lucide-circle-alert" title="Sonuç bulunamadı" />

    <section v-if="r && r.decision" class="pt-6">
      <div class="flex items-center gap-3">
        <span class="flex size-14 items-center justify-center rounded-full" :class="approved ? 'bg-primary text-inverted' : 'bg-muted text-highlighted'">
          <UIcon :name="approved ? 'i-lucide-check' : 'i-lucide-x'" class="size-8" aria-hidden="true" />
        </span>
        <div>
          <h1 class="font-condensed text-3xl font-bold text-highlighted">
            {{ approved ? 'Bakım bildirimi açıldı' : 'Uyarı reddedildi' }}
          </h1>
          <p class="text-muted">
            {{ r.name }} · risk {{ r.score }} ({{ r.band.label }})
          </p>
        </div>
      </div>

      <dl v-if="approved && r.sap" class="mt-6 divide-y divide-default rounded-lg border border-default">
        <div class="flex flex-col gap-1 p-4">
          <dt class="text-sm text-muted">
            SAP bildirim numarası
          </dt>
          <dd class="font-condensed text-5xl font-bold tracking-wide text-highlighted">
            {{ r.sap.notif_no }}
          </dd>
        </div>
        <div class="grid grid-cols-[8rem_1fr] gap-2 p-4 text-sm">
          <dt class="text-muted">
            Kısa metin
          </dt>
          <dd class="font-medium">
            {{ r.sap.short_text }}
          </dd>
          <dt class="text-muted">
            Öncelik
          </dt>
          <dd class="font-medium">
            {{ r.sap.priority }}
          </dd>
          <dt class="text-muted">
            Önerilen iş
          </dt>
          <dd class="font-medium">
            {{ r.action.task }} ({{ r.action.duration }})
          </dd>
          <dt class="text-muted">
            Bildirim
          </dt>
          <dd class="flex items-center gap-1.5 font-medium">
            <UIcon name="i-lucide-bell-ring" class="size-4 text-primary" aria-hidden="true" />
            {{ r.notified.join(', ') }} bilgilendirildi
          </dd>
        </div>
      </dl>

      <div v-else class="mt-6 rounded-lg border border-default p-4">
        <p class="text-sm text-muted">
          Ret nedeni
        </p>
        <p class="text-lg font-semibold text-highlighted">
          {{ r.decision.reject_label }}
        </p>
        <p class="mt-2 text-sm text-toned">
          SAP'ye kayıt açılmadı. Bu ret, modelin bir sonraki eğitiminde bu makine için eşiği ve faktörleri düzeltmekte kullanılır.
        </p>
      </div>

      <p class="mt-4 text-sm text-muted">
        Uyarıdan karara geçen süre: <strong class="text-default">{{ fmtSeconds(r.decision.latency_s) }}</strong>
        <span class="text-dimmed"> · hedef 2 dakikadan kısa</span>
      </p>

      <div class="mt-8 grid gap-3 sm:grid-cols-2">
        <UButton to="/" label="Risk listesine dön" icon="i-lucide-list" size="xl" block class="h-16 text-lg" />
        <UButton :to="`/makine/${r.machine_id}`" label="Makine kartı" color="neutral" variant="outline" size="xl" block class="h-16 text-lg" />
      </div>
    </section>
  </div>
</template>
