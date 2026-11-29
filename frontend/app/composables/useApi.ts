import type {
  AlertResult, Clock, Health, Kpi, MachineDetail, MachineRisk, RejectReason, TrendPoint
} from '~/types/api'

/** Backend'e giden tüm çağrılar buradan geçer. Tarayıcıda hiçbir API anahtarı yoktur. */
export function useApi() {
  const { public: { apiBase } } = useRuntimeConfig()
  const api = $fetch.create({ baseURL: apiBase })

  return {
    health: () => api<Health>('/api/health'),
    clock: () => api<Clock>('/api/clock'),
    advance: (hours: number) => api<Clock>('/api/clock/advance', { method: 'POST', body: { hours } }),
    resetClock: () => api<Clock>('/api/clock/reset', { method: 'POST' }),
    fleet: () => api<MachineRisk[]>('/api/fleet'),
    machine: (id: string) => api<MachineDetail>(`/api/machines/${id}`),
    trend: (id: string) => api<TrendPoint[]>(`/api/machines/${id}/trend`),
    alert: (id: number) => api<AlertResult>(`/api/alerts/${id}`),
    approve: (id: number) => api<AlertResult>(`/api/alerts/${id}/decision`, { method: 'POST', body: { action: 'onay' } }),
    reject: (id: number, reason: RejectReason) =>
      api<AlertResult>(`/api/alerts/${id}/decision`, { method: 'POST', body: { action: 'ret', reject_reason: reason } }),
    vote: (id: number, sensible: boolean) => api(`/api/alerts/${id}/vote`, { method: 'POST', body: { sensible } }),
    kpi: () => api<Kpi>('/api/kpi')
  }
}
