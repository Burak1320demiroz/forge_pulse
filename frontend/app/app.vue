<script setup lang="ts">
import { tr } from '@nuxt/ui/locale'

const { clock, refresh } = useSimClock()
const route = useRoute()
onMounted(refresh)

const nav = [
  { to: '/', label: 'Saha', icon: 'i-lucide-smartphone' },
  { to: '/pano', label: 'Pano', icon: 'i-lucide-layout-dashboard' }
]
const isActive = (to: string) => (to === '/' ? route.path === '/' || route.path.startsWith('/makine') || route.path.startsWith('/sonuc') : route.path.startsWith(to))
</script>

<template>
  <UApp :locale="tr">
    <header class="sticky top-0 z-30 border-b border-default bg-default/95 backdrop-blur">
      <div class="mx-auto flex h-14 max-w-6xl items-center gap-3 px-4">
        <NuxtLink to="/" class="flex min-h-12 items-center gap-2 font-condensed text-2xl font-bold text-highlighted">
          <UIcon name="i-lucide-activity" class="size-6 text-primary" aria-hidden="true" />
          ForgePulse
        </NuxtLink>
        <nav class="ml-2 flex gap-1" aria-label="Ana menü">
          <UButton
            v-for="n in nav"
            :key="n.to"
            :to="n.to"
            :icon="n.icon"
            :label="n.label"
            :variant="isActive(n.to) ? 'soft' : 'ghost'"
            :color="isActive(n.to) ? 'primary' : 'neutral'"
            size="lg"
          />
        </nav>
        <div class="ml-auto flex items-center gap-2">
          <p v-if="clock" class="hidden text-right text-sm leading-tight sm:block">
            <span class="block font-semibold text-highlighted">{{ fmtDateTime(clock.ts) }}</span>
            <span class="text-muted">{{ clock.shift }}</span>
          </p>
          <UBadge color="neutral" variant="outline" icon="i-lucide-flask-conical" class="hidden md:inline-flex">
            Sentetik veri
          </UBadge>
          <UColorModeButton size="lg" />
        </div>
      </div>
    </header>
    <main class="mx-auto max-w-6xl px-4 pt-4 pb-32">
      <NuxtPage />
    </main>
  </UApp>
</template>
