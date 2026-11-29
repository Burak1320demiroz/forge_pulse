import type { Clock } from '~/types/api'

/**
 * Simülasyon saati: tüm ekranların tek ortak kaynağı.
 * Ekranlar `clock.value?.h` değişince kendi verisini yeniden çeker.
 */
export function useSimClock() {
  const clock = useState<Clock | null>('sim-clock', () => null)
  const api = useApi()

  async function refresh() {
    clock.value = await api.clock()
  }
  async function advance(hours: number) {
    clock.value = await api.advance(hours)
  }
  async function reset() {
    clock.value = await api.resetClock()
  }

  return { clock: readonly(clock), refresh, advance, reset }
}
