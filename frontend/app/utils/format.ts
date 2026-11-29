const dtf = new Intl.DateTimeFormat('tr-TR', { day: 'numeric', month: 'long', hour: '2-digit', minute: '2-digit' })
const tf = new Intl.DateTimeFormat('tr-TR', { hour: '2-digit', minute: '2-digit' })

export const fmtDateTime = (iso: string) => dtf.format(new Date(iso))
export const fmtTime = (iso: string) => tf.format(new Date(iso))
export const pct = (x: number | null | undefined, digits = 0) =>
  x == null ? '—' : `%${(x * 100).toFixed(digits).replace('.', ',')}`
export const num = (x: number | null | undefined, digits = 1) =>
  x == null ? '—' : x.toFixed(digits).replace('.', ',')

export function fmtSeconds(s: number | null | undefined) {
  if (s == null) return '—'
  if (s < 60) return `${Math.round(s)} sn`
  return `${Math.floor(s / 60)} dk ${Math.round(s % 60)} sn`
}

export const STATUS_LABEL = {
  calisiyor: 'Çalışıyor',
  plansiz_durus: 'Plansız duruşta',
  planli_bakim: 'Planlı bakımda'
} as const

export const CAUSE_LABEL: Record<string, string> = {
  rulman_asinmasi: 'Rulman aşınması',
  cevrim_kaymasi: 'Çevrim kayması',
  mikro_durus: 'Besleme / sensör',
  asiri_isinma: 'Aşırı ısınma',
  bakim_gecikmesi: 'Geciken bakım',
  ani_ariza: 'Ani elektrik arızası'
}

export const SOURCE_LABEL = {
  llm: 'Dil modeli',
  onbellek: 'Dil modeli (önbellek)',
  sablon: 'Şablon metin'
} as const
