export interface SliderDef {
  id: 'air_temp' | 'process_temp' | 'rpm' | 'torque' | 'tool_wear'
  label: string
  min: number
  max: number
  step: number
  val: number
  key: string
  up: string
  dn: string
}

export const sliderDefs: SliderDef[] = [
  {
    id: 'air_temp',
    label: 'Air Temp [K]',
    min: 295,
    max: 305,
    step: 0.1,
    val: 300,
    key: 'Air temperature [K]',
    up: '↑ Isınma artar, HDF riski yükselir',
    dn: '↓ Soğuk ortam, yoğuşma riski'
  },
  {
    id: 'process_temp',
    label: 'Process Temp [K]',
    min: 305,
    max: 315,
    step: 0.1,
    val: 310,
    key: 'Process temperature [K]',
    up: '↑ Aşırı ısınma, termal stres artar',
    dn: '↓ Yetersiz proses sıcaklığı'
  },
  {
    id: 'rpm',
    label: 'Rotational Speed [rpm]',
    min: 1000,
    max: 3000,
    step: 1,
    val: 1500,
    key: 'Rotational speed [rpm]',
    up: '↑ Titreşim ve aşınma artar, OSF riski',
    dn: '↓ Düşük verimlilik, tork yükü artar'
  },
  {
    id: 'torque',
    label: 'Torque [Nm]',
    min: 3,
    max: 80,
    step: 0.1,
    val: 40,
    key: 'Torque [Nm]',
    up: '↑ Mekanik zorlanma, PWF/OSF riski',
    dn: '↓ Yetersiz kesme kuvveti'
  },
  {
    id: 'tool_wear',
    label: 'Tool Wear [min]',
    min: 0,
    max: 260,
    step: 1,
    val: 100,
    key: 'Tool wear [min]',
    up: '↑ Takım körelir, TWF riski artar',
    dn: '↓ Taze takım, düşük risk'
  }
]
