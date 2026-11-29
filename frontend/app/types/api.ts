// Backend şemalarının (backend/schemas.py) TypeScript karşılığı

export type BandKey = 'kritik' | 'yuksek' | 'izle' | 'normal'
export type MachineStatus = 'calisiyor' | 'plansiz_durus' | 'planli_bakim'
export type RejectReason = 'sorun_yok' | 'neden_mantiksiz' | 'bakim_planli'

export interface Band { key: BandKey, label: string, icon: string }

export interface Clock {
  h: number
  ts: string
  shift: string
  horizon_h: number
  min_h: number
  max_h: number
}

export interface MachineRisk {
  machine_id: string
  name: string
  line: string
  type_label: string
  score: number
  band: Band
  delta_4h: number
  status: MachineStatus
  top_factor: string | null
  alert_id: number | null
  decision: 'onay' | 'ret' | null
}

export interface Factor {
  feature: string
  group: string
  label: string
  value_text: string
  normal_text: string
  shap: number
  share: number
}

export interface Action { group: string, task: string, duration: string, sap_short: string }

export interface SimilarNotification {
  notif_no: string
  date: string
  short_text: string
  downtime_min: number
  same_machine: boolean
}

export interface DecisionOut {
  action: 'onay' | 'ret'
  reject_reason: RejectReason | null
  reject_label: string | null
  sap_notif_no: string | null
  decided_at: string
  latency_s: number
}

export interface MachineDetail {
  machine_id: string
  name: string
  line: string
  type_label: string
  clock: Clock
  score: number
  probability: number
  band: Band
  status: MachineStatus
  factors: Factor[]
  narrative: string
  narrative_source: 'llm' | 'onbellek' | 'sablon'
  narrative_model: string | null
  action: Action
  similar: SimilarNotification[]
  alert_id: number | null
  decision: DecisionOut | null
  vote: boolean | null
  llm_payload: Record<string, unknown>
}

export interface TrendPoint { h: number, ts: string, score: number, stop: boolean }

export interface AlertResult {
  alert_id: number
  machine_id: string
  name: string
  score: number
  band: Band
  action: Action
  decision: DecisionOut | null
  sap: { notif_no: string, short_text: string, priority: string, created_ts: string } | null
  notified: string[]
}

export interface EventMetrics {
  events: number
  capture_rate: number
  capture_rate_predictable: number
  median_lead_h: number | null
  alerts: number
  false_alarms: number
  false_alarm_per_machine_week: number
  alert_precision: number
  capture_by_cause: Record<string, number>
}

export interface Kpi {
  data_label: string
  backtest: {
    period: string
    model: EventMetrics
    baseline: EventMetrics & { quantile: number }
    capture_at_fa: Record<string, { model: number, baseline: number }>
    tradeoff: {
      model: { threshold: number, capture: number, fa: number }[]
      baseline: { quantile: number, capture: number, fa: number }[]
    }
    shap_cause: { n: number, top3_correct_rate: number, top1_correct_rate: number, by_cause: Record<string, number> }
    row_metrics: { roc_auc: number, pr_auc: number, positive_rate: number }
    global_importance: { feature: string, label: string, mean_abs_shap: number }[]
  }
  live: {
    alerts: number
    decisions: number
    approved: number
    rejected: number
    reject_reasons: Record<string, number>
    median_decision_s: number | null
    sensible_rate: number | null
    votes: number
    llm_share: number | null
  }
  targets: Record<string, number | string>
}

export interface Health {
  status: string
  data: string
  model: string
  llm: { enabled: boolean, models: string[] }
  threshold: number
}
