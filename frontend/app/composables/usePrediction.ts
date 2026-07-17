import { ref, reactive, computed } from 'vue'

export interface ModelMetric {
  accuracy: number
  f1: number
  auc: number
}

export interface ModelInfo {
  best_model: string
  metrics: Record<string, ModelMetric>
  dataset_stats?: {
    total_rows: number
    failure_rate: number
  }
  optimal_ranges?: Record<string, { min: number; max: number; mean: number }>
  feature_importance?: Record<string, Record<string, number>>
  critical_thresholds?: {
    top3_features: string[]
    differences: Record<string, number>
  }
}

export interface OptData {
  optimal_ranges?: Record<string, { min: number; max: number; mean: number }>
  quality_production_params?: Record<string, number>
  fast_production_params?: Record<string, number>
  danger_zone?: Record<string, { mean: number; q75: number }> & {
    failure_type_counts?: Record<string, number>
    top_failure_type?: string
  }
  critical_thresholds?: {
    top3_features: string[]
    differences: Record<string, number>
  }
}

export interface DataRow {
  UDI: number
  Type: string
  'Rotational speed [rpm]': number
  'Torque [Nm]': number
  'Tool wear [min]': number
  'Air temperature [K]': number
  'Process temperature [K]': number
  'Machine failure': number
}

// Module-level shared state to ensure reactivity across all components
const isOnline = ref(false)
const isBackendLoading = ref(true)
const modelInfo = ref<ModelInfo | null>(null)
const optData = ref<OptData | null>(null)
const dataset = ref<DataRow[]>([])

const sliders = reactive({
  type: 'M',
  air_temp: 300,
  process_temp: 310,
  rpm: 1500,
  torque: 40,
  tool_wear: 100
})

const currentProb = ref(0)
const currentRisk = ref('LOW')
const hasPredicted = ref(false)
const isAiLoading = ref(false)
const aiReportText = ref('')
const showAiReport = ref(false)

const modelExplanations = reactive<Record<string, { text: string; loading: boolean }>>({
  LogisticRegression: { text: '', loading: false },
  RandomForest: { text: '', loading: false },
  XGBoost: { text: '', loading: false }
})

// xAI LIME & SHAP state
const limeExplanation = ref<any[] | null>(null)
const shapExplanation = ref<Record<string, number> | null>(null)
const explainBaseValue = ref<number | null>(null)
const isExplainLoading = ref(false)

const showHelpModal = ref(false)
const groqApiKey = ref('')

export const usePrediction = () => {
  const API = 'http://localhost:5000'
  const GROQ_MODEL = 'meta-llama/llama-4-scout-17b-16e-instruct'

  if (typeof window !== 'undefined' && !groqApiKey.value) {
    groqApiKey.value = localStorage.getItem('GROQ_API_KEY') || ''
  }

  const setApiKey = (key: string) => {
    groqApiKey.value = key
    if (typeof window !== 'undefined') {
      localStorage.setItem('GROQ_API_KEY', key)
    }
  }

  // Fetch status & configs
  const initProject = async () => {
    isBackendLoading.value = true
    try {
      const [statusRes, infoRes, dataRes, optRes] = await Promise.all([
        fetch(`${API}/api/status`).then(r => r.json()),
        fetch(`${API}/api/model-info`).then(r => r.json()),
        fetch(`${API}/api/dataset`).then(r => r.json()),
        fetch(`${API}/api/optimization-analysis`).then(r => r.json())
      ])

      isOnline.value = statusRes.model_loaded
      modelInfo.value = infoRes
      optData.value = optRes
      dataset.value = dataRes

      // Initial explanations fetch
      fetchModelExplanations()
    } catch (e) {
      console.error('Backend connection error:', e)
      isOnline.value = false
    } finally {
      isBackendLoading.value = false
    }
  }

  // Single model AI explanation
  const fetchSingleExplanation = async (name: string) => {
    if (!modelInfo.value) return
    modelExplanations[name].loading = true
    modelExplanations[name].text = ''

    const key = groqApiKey.value
    if (!key || key.includes('BURAYA')) {
      modelExplanations[name].text = 'API key eksik'
      modelExplanations[name].loading = false
      return
    }

    const met = modelInfo.value.metrics[name]
    const isBest = name === modelInfo.value.best_model
    const sys = 'Sen makine ogrenmesi uzmanisin. 2 cumleyi gecme. Turkce, sade, teknik olmayan dil. Sayilari yorumla.'
    
    // Prompt builder
    const acc = (met.accuracy * 100).toFixed(1)
    const f1 = (met.f1 * 100).toFixed(1)
    const auc = (met.auc * 100).toFixed(1)
    let extra = ''
    if (name === 'LogisticRegression') {
      extra = 'Ozellikle F1 ile Accuracy arasindaki buyuk farka dikkat cek.'
    } else if (isBest) {
      extra = 'Bu en iyi modelim. Neden aktif model olarak secildigini 2 cumlede acikla.'
    }
    const usr = `Predictive maintenance modelim su sonuclari verdi:\nAccuracy: ${acc}%, F1: ${f1}%, AUC: ${auc}%\nBu modelin guclu ve zayif yonlerini 2 cumlede acikla. ${extra}`

    try {
      const res = await fetch('https://api.groq.com/openai/v1/chat/completions', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${key}`
        },
        body: JSON.stringify({
          model: GROQ_MODEL,
          messages: [
            { role: 'system', content: sys },
            { role: 'user', content: usr }
          ],
          temperature: 0.5,
          max_tokens: 200
        })
      })
      if (!res.ok) throw new Error('API hatasi')
      const data = await res.json()
      modelExplanations[name].text = data.choices[0].message.content.trim()
    } catch (e) {
      modelExplanations[name].text = 'Aciklama yuklenemedi'
    } finally {
      modelExplanations[name].loading = false
    }
  }

  const fetchModelExplanations = async () => {
    if (!modelInfo.value) return
    const names = Object.keys(modelInfo.value.metrics)
    for (let i = 0; i < names.length; i++) {
      if (i > 0) await new Promise(r => setTimeout(r, 200))
      fetchSingleExplanation(names[i])
    }
  }

  // Fetch LIME and SHAP explainability on-demand
  const fetchExplain = async () => {
    isExplainLoading.value = true
    try {
      const res = await fetch(`${API}/api/explain`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          air_temp: sliders.air_temp,
          process_temp: sliders.process_temp,
          rpm: sliders.rpm,
          torque: sliders.torque,
          tool_wear: sliders.tool_wear,
          type: sliders.type
        })
      })
      const d = await res.json()
      if (d.error) return
      limeExplanation.value = d.lime
      shapExplanation.value = d.shap
      explainBaseValue.value = d.base_value
    } catch (e) {
      console.error('Error fetching explanations:', e)
    } finally {
      isExplainLoading.value = false
    }
  }

  // Predict
  const doPrediction = async () => {
    try {
      const res = await fetch(`${API}/api/predict`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          air_temp: sliders.air_temp,
          process_temp: sliders.process_temp,
          rpm: sliders.rpm,
          torque: sliders.torque,
          tool_wear: sliders.tool_wear,
          type: sliders.type
        })
      })
      const d = await res.json()
      if (d.error) {
        alert(d.error)
        return
      }
      currentProb.value = d.failure_probability * 100
      currentRisk.value = d.risk_level
      hasPredicted.value = true

      // Trigger LIME & SHAP calculation automatically after predict
      fetchExplain()
    } catch (e) {
      console.error(e)
    }
  }

  // AI report
  const doAI = async () => {
    if (!hasPredicted.value) {
      alert('Önce tahmin yapın')
      return
    }
    const key = groqApiKey.value
    if (!key || key.includes('BURAYA')) {
      alert('API key eksik - Lütfen geçerli bir Groq API Key girin.')
      return
    }

    showAiReport.value = true
    isAiLoading.value = true
    aiReportText.value = ''

    const optRPM = modelInfo.value?.optimal_ranges?.['Rotational speed [rpm]'] || {}
    const optTorque = modelInfo.value?.optimal_ranges?.['Torque [Nm]'] || {}
    const topFeat = modelInfo.value?.critical_thresholds?.top3_features?.[0] || 'Torque'
    const ds = modelInfo.value?.dataset_stats || {}

    const sys = 'Sen bir uretim muhendisi asistanisin. SADECE verilen 3 baslik formatinda Turkce yanit ver.'
    const usr = `Senaryo: Tip=${sliders.type}, AirTemp=${sliders.air_temp}K, ProcTemp=${sliders.process_temp}K, RPM=${sliders.rpm}, Tork=${sliders.torque}Nm, Takim Asınması=${sliders.tool_wear}dk
Tahmin: %${currentProb.value.toFixed(1)} ariza olasiligi, Risk: ${currentRisk.value}
En kritik parametre: ${topFeat}
Veri ozeti: ${ds.total_rows || 10000} kayit, genel ariza %${ds.failure_rate || 3.4}
Optimal RPM araligi: ${optRPM.min || 1168}-${optRPM.max || 2886}
Optimal Tork araligi: ${optTorque.min || 3.8}-${optTorque.max || 76.6}

MUTLAKA su formatta yanit ver:
[RISK] 2 cumle risk degerlendirmesi
[AKSIYON] - oneri 1
- oneri 2
- oneri 3
[KARSILASTIRMA] 2 cumle karsilastirma`

    try {
      const res = await fetch('https://api.groq.com/openai/v1/chat/completions', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${key}`
        },
        body: JSON.stringify({
          model: GROQ_MODEL,
          messages: [
            { role: 'system', content: sys },
            { role: 'user', content: usr }
          ],
          temperature: 0.5
        })
      })
      if (!res.ok) throw new Error('API Hatasi')
      const data = await res.json()
      aiReportText.value = data.choices[0].message.content
    } catch (e: any) {
      aiReportText.value = `Hata: ${e.message}`
    } finally {
      isAiLoading.value = false
    }
  }

  // Apply quick scenarios
  const applyScenario = (s: any) => {
    sliders.type = s.type
    sliders.air_temp = s.air
    sliders.process_temp = s.proc
    sliders.rpm = s.rpm
    sliders.torque = s.torque
    sliders.tool_wear = s.tool
    doPrediction()
  }

  return {
    API,
    isOnline,
    isBackendLoading,
    modelInfo,
    optData,
    dataset,
    sliders,
    currentProb,
    currentRisk,
    hasPredicted,
    isAiLoading,
    aiReportText,
    showAiReport,
    modelExplanations,
    limeExplanation,
    shapExplanation,
    explainBaseValue,
    isExplainLoading,
    showHelpModal,
    groqApiKey,
    setApiKey,
    initProject,
    fetchSingleExplanation,
    doPrediction,
    doAI,
    applyScenario,
    fetchExplain
  }
}
