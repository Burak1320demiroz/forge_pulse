<script setup lang="ts">
const { optData } = usePrediction()

const feats = [
  'Air temperature [K]',
  'Process temperature [K]',
  'Rotational speed [rpm]',
  'Torque [Nm]',
  'Tool wear [min]'
]

const shortNames: Record<string, string> = {
  'Air temperature [K]': 'Air Temp',
  'Process temperature [K]': 'Proc Temp',
  'Rotational speed [rpm]': 'RPM',
  'Torque [Nm]': 'Tork',
  'Tool wear [min]': 'Tool Wear'
}

// Compute values for Quality Production
const qualityParams = computed(() => {
  if (!optData.value) return []
  return feats.map(f => {
    const v = optData.value?.quality_production_params?.[f]
    const r = optData.value?.optimal_ranges?.[f] || {}
    return {
      name: shortNames[f] || f,
      val: typeof v === 'number' ? v.toFixed(1) : '?',
      range: `Optimal: ${r.min ?? '?'} – ${r.max ?? '?'}`
    }
  })
})

// Compute values for Fast Production
const fastParams = computed(() => {
  if (!optData.value) return []
  return feats.map(f => {
    const v = optData.value?.fast_production_params?.[f]
    const r = optData.value?.optimal_ranges?.[f] || {}
    return {
      name: shortNames[f] || f,
      val: typeof v === 'number' ? v.toFixed(1) : '?',
      range: `Optimal: ${r.min ?? '?'} – ${r.max ?? '?'}`
    }
  })
})

// Compute values for Danger Zone
const dangerParams = computed(() => {
  if (!optData.value) return []
  const dz = optData.value?.danger_zone || {}
  return feats.map(f => {
    const dv = (dz as any)[f] || {}
    return {
      name: shortNames[f] || f,
      val: typeof dv.mean === 'number' ? dv.mean.toFixed(1) : dv.mean ?? '?',
      range: `Kritik eşik (Q75): ${dv.q75 ?? '?'}`
    }
  })
})

// Compute failure type statistics
const failureStats = computed(() => {
  if (!optData.value) return null
  const dz = optData.value?.danger_zone || {}
  const ftc = (dz as any).failure_type_counts || {}
  const maxFt = Math.max(...Object.values(ftc).map(v => Number(v)), 1)
  const topFt = (dz as any).top_failure_type || '?'
  const totalFail = Object.values(ftc).reduce((a, b) => Number(a) + Number(b), 0) || 1
  
  const types = ['TWF', 'HDF', 'PWF', 'OSF', 'RNF']
  const barRows = types.map(t => {
    const count = ftc[t] || 0
    const pct = (count / maxFt) * 100
    return {
      type: t,
      count,
      pct
    }
  })
  
  const topFtPct = (((ftc[topFt] || 0) / totalFail) * 100).toFixed(0)
  
  return {
    topFt,
    topFtPct,
    barRows
  }
})

// Compute Critical Thresholds
const criticalThresholds = computed(() => {
  if (!optData.value) return []
  const ct = optData.value?.critical_thresholds || {}
  const top3 = ct.top3_features || []
  const diffs = ct.differences || {}
  const maxDiff = Math.max(...Object.values(diffs).map(v => Number(v)), 1)
  
  return top3.map(f => {
    const diff = diffs[f] || 0
    const normalMean = optData.value?.optimal_ranges?.[f]?.mean || 0
    const dangerMean = (optData.value?.danger_zone as any)?.[f]?.mean || 0
    const pct = (diff / maxDiff) * 100
    return {
      name: f,
      normalMean: normalMean.toFixed(1),
      dangerMean: dangerMean.toFixed(1),
      diff: diff.toFixed(1),
      pct
    }
  })
})
</script>

<template>
  <div v-if="optData" class="section" id="sec-opt" style="animation-delay: 0.4s">
    <div class="section-title">🎯 Üretim Optimizasyon Rehberi</div>
    <div class="section-sub">/api/optimization-analysis verilerinden otomatik hesaplanır</div>
    
    <div class="opt-grid">
      <!-- Kaliteli Üretim -->
      <div class="card opt-card">
        <div class="opt-card-title" style="border-bottom: 2px solid var(--accent); color: var(--accent)">
          🏆 Kaliteli Üretim
        </div>
        <div v-for="p in qualityParams" :key="p.name" class="opt-param">
          <div class="opt-param-name">{{ p.name }}</div>
          <div class="opt-param-val" style="color: var(--accent)">{{ p.val }}</div>
          <div class="opt-param-range">{{ p.range }}</div>
        </div>
        <div class="opt-note">H tipi ürün, arızasız kayıtlar baz alınmıştır</div>
      </div>
      
      <!-- Hızlı Üretim -->
      <div class="card opt-card">
        <div class="opt-card-title" style="border-bottom: 2px solid var(--success); color: var(--success)">
          ⚡ Hızlı Üretim
        </div>
        <div v-for="p in fastParams" :key="p.name" class="opt-param">
          <div class="opt-param-name">{{ p.name }}</div>
          <div class="opt-param-val" style="color: var(--success)">{{ p.val }}</div>
          <div class="opt-param-range">{{ p.range }}</div>
        </div>
        <div class="opt-note">Yüksek RPM + arızasız kayıtlar baz alınmıştır</div>
      </div>
      
      <!-- Danger Zone -->
      <div class="card opt-card">
        <div class="opt-card-title" style="border-bottom: 2px solid var(--danger); color: var(--danger)">
          ⚠️ Tehlike Bölgesi
        </div>
        <div v-for="p in dangerParams" :key="p.name" class="opt-param">
          <div class="opt-param-name">{{ p.name }}</div>
          <div class="opt-param-val" style="color: var(--danger)">{{ p.val }}</div>
          <div class="opt-param-range">{{ p.range }}</div>
        </div>
        
        <!-- Failure Type Distribution -->
        <div v-if="failureStats" style="margin-top: 12px; padding-top: 8px; border-top: 1px solid var(--border)">
          <div style="font-size: 0.75rem; color: var(--danger); font-weight: 700; margin-bottom: 8px">
            ⚠️ En sık arıza: {{ failureStats.topFt }} (%{{ failureStats.topFtPct }})
          </div>
          <div class="opt-failure-bar">
            <div 
              v-for="row in failureStats.barRows" 
              :key="row.type" 
              class="fail-bar-row"
            >
              <span style="min-width: 35px">{{ row.type }}</span>
              <div class="bar-bg">
                <div class="bar-fill" :style="{ width: `${row.pct}%`, background: 'var(--danger)' }"></div>
              </div>
              <span>{{ row.count }}</span>
            </div>
          </div>
        </div>
        <div class="opt-note">Arızalı kayıtların istatistikleri</div>
      </div>
    </div>
    
    <!-- Critical thresholds bottom section -->
    <div class="critical-section" id="crit-section">
      <div style="font-size: 1rem; font-weight: 700; color: var(--text); margin-bottom: 12px">
        🔍 Kritik Parametreler
      </div>
      <div v-for="ct in criticalThresholds" :key="ct.name" class="crit-row">
        <div class="crit-name">{{ ct.name }}</div>
        <div class="crit-vals">
          Arızalı ort: {{ ct.dangerMean }} | Sağlıklı ort: {{ ct.normalMean }} | Fark: +{{ ct.diff }}
        </div>
        <div class="crit-bar-bg">
          <div class="crit-bar-fill" :style="{ width: `${ct.pct}%` }"></div>
        </div>
      </div>
    </div>
  </div>
</template>
