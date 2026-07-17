<script setup lang="ts">
import { ref, computed } from 'vue'
import { sliderDefs } from '~/utils/constants'

const { 
  currentProb, 
  currentRisk, 
  hasPredicted, 
  modelInfo, 
  sliders,
  limeExplanation,
  shapExplanation,
  explainBaseValue,
  isExplainLoading
} = usePrediction()

const activeTab = ref('deviations')

// Compute color class/style for the big metric text
const metricStyle = computed(() => {
  if (!hasPredicted.value) return { color: '', textShadow: '' }
  if (currentProb.value < 30) {
    return { color: 'var(--success)' }
  } else if (currentProb.value < 80) {
    return { color: 'var(--warning)' }
  } else {
    return { color: 'var(--danger)' }
  }
})

const riskBadgeClass = computed(() => {
  if (!hasPredicted.value) return ''
  if (currentProb.value < 30) {
    return 'risk-badge badge-success'
  } else if (currentProb.value < 80) {
    return 'risk-badge warning-badge'
  } else {
    return 'risk-badge badge-danger'
  }
})

const riskBadgeStyle = computed(() => {
  if (currentProb.value >= 30 && currentProb.value < 80) {
    return {
      background: 'rgba(245, 158, 11, 0.15)',
      color: 'var(--warning)'
    }
  }
  return {}
})

// Calculate feature deviations dynamically
const featureCards = computed(() => {
  if (!modelInfo.value) return []
  const fi = modelInfo.value.feature_importance?.RandomForest || {}
  const sorted = Object.entries(fi).sort((a, b) => b[1] - a[1]).slice(0, 4)
  
  return sorted.map(([name]) => {
    const sl = sliderDefs.find(s => s.key === name)
    const curVal = sl ? sliders[sl.id] : '?'
    const opt = modelInfo.value?.optimal_ranges?.[name]
    const optVal = opt ? opt.mean.toFixed(1) : '?'
    
    let dev = '?'
    let devColor = 'var(--success)'
    
    if (opt && sl) {
      const curNum = sliders[sl.id]
      const devNum = ((curNum - opt.mean) / opt.mean) * 100
      dev = devNum.toFixed(1)
      devColor = Math.abs(devNum) > 5 ? 'var(--danger)' : 'var(--success)'
    }
    
    return {
      name,
      curVal,
      optVal,
      dev,
      devColor
    }
  })
})

// Format LIME rules for UI rendering
const formattedLime = computed(() => {
  if (!limeExplanation.value) return []
  const maxWeight = Math.max(...limeExplanation.value.map(x => Math.abs(x[1])), 0.001)
  return limeExplanation.value.map(([rule, weight]) => {
    const pct = Math.min((Math.abs(weight) / maxWeight) * 100, 100)
    return {
      rule,
      weight: (weight * 100).toFixed(1),
      isPositive: weight > 0,
      pct
    }
  })
})

// Format SHAP values for UI rendering
const formattedShap = computed(() => {
  if (!shapExplanation.value) return []
  const entries = Object.entries(shapExplanation.value)
  const maxVal = Math.max(...entries.map(x => Math.abs(x[1])), 0.001)
  return entries.map(([name, val]) => {
    const pct = Math.min((Math.abs(val) / maxVal) * 100, 100)
    return {
      name: name.split(' [')[0], // Shorten name
      val: val.toFixed(4),
      isPositive: val > 0,
      pct
    }
  })
})
</script>

<template>
  <div class="result-panel">
    <div class="big-metric card">
      <div class="title">Tahmini Arıza Olasılığı</div>
      <div 
        :class="['value', { pulse: hasPredicted && currentProb >= 80 }]" 
        :style="metricStyle"
      >
        {{ hasPredicted ? `%${currentProb.toFixed(1)}` : '— %' }}
      </div>
      <div>
        <span 
          v-if="hasPredicted" 
          :class="riskBadgeClass" 
          :style="riskBadgeStyle"
        >
          {{ currentRisk }}
        </span>
      </div>
    </div>
    
    <!-- Tab Navigation -->
    <div class="tab-nav">
      <button 
        :class="['tab-btn', { active: activeTab === 'deviations' }]"
        @click="activeTab = 'deviations'"
      >
        📊 Sapmalar & AI Raporu
      </button>
      <button 
        :class="['tab-btn', { active: activeTab === 'xai' }]"
        @click="activeTab = 'xai'"
      >
        🧠 xAI Açıklamaları (LIME & SHAP)
      </button>
    </div>
    
    <!-- TAB CONTENT 1: DEVIATIONS & AI REPORT -->
    <div v-show="activeTab === 'deviations'">
      <div class="feat-cards">
        <div v-for="fc in featureCards" :key="fc.name" class="feat-card">
          <div class="fc-name">{{ fc.name }}</div>
          <div class="fc-val">{{ fc.curVal }}</div>
          <div class="fc-opt">Optimal: {{ fc.optVal }}</div>
          <div class="fc-dev" :style="{ color: fc.devColor }">
            Sapma: {{ fc.dev }}%
          </div>
        </div>
      </div>
      <AiReport />
    </div>

    <!-- TAB CONTENT 2: LIME & SHAP EXPLANATIONS -->
    <div v-show="activeTab === 'xai'" class="xai-container">
      <div v-if="isExplainLoading" class="xai-loading">
        <div class="spinner"></div>
        <span>xAI Analizi Yapılıyor... (LIME & SHAP)</span>
      </div>
      
      <div v-else-if="!limeExplanation" class="xai-empty">
        Tahmin yapıldıktan sonra xAI analizi otomatik yüklenecektir.
      </div>
      
      <div v-else class="xai-content">
        <!-- LIME SECTION -->
        <div class="xai-section">
          <div class="xai-title">
            🎯 LIME Yerel Karar Kuralları
            <span class="xai-badge">Lokal Katkı</span>
          </div>
          <div class="xai-desc">
            Bu spesifik çalışma durumu için en kritik kurallar ve arıza olasılığına etkileri:
          </div>
          
          <div class="lime-list">
            <div v-for="lime in formattedLime" :key="lime.rule" class="xai-row">
              <div class="xai-row-label">{{ lime.rule }}</div>
              <div class="xai-bar-wrap">
                <div 
                  class="xai-bar-fill" 
                  :style="{ 
                    width: `${lime.pct}%`, 
                    background: lime.isPositive ? 'var(--danger)' : 'var(--success)' 
                  }"
                ></div>
              </div>
              <div 
                class="xai-row-val" 
                :style="{ color: lime.isPositive ? 'var(--danger)' : 'var(--success)' }"
              >
                {{ lime.isPositive ? '+' : '' }}{{ lime.weight }}%
              </div>
            </div>
          </div>
        </div>
        
        <!-- SHAP SECTION -->
        <div class="xai-section" style="margin-top: 16px; border-top: 1px solid var(--border); padding-top: 16px">
          <div class="xai-title">
            🧬 SHAP Değişken Etki Analizi
            <span class="xai-badge">Küresel & Yerel Katkı</span>
          </div>
          <div class="xai-desc">
            Değişkenlerin, ortalama arıza riskine (%{{ ((explainBaseValue || 0) * 100).toFixed(1) }}) göre eklediği/çıkardığı pay (Shapley Değeri):
          </div>
          
          <div class="shap-list">
            <div v-for="shap in formattedShap" :key="shap.name" class="xai-row">
              <div class="xai-row-label">{{ shap.name }}</div>
              <div class="xai-bar-wrap">
                <div 
                  class="xai-bar-fill" 
                  :style="{ 
                    width: `${shap.pct}%`, 
                    background: shap.isPositive ? 'var(--danger)' : 'var(--success)' 
                  }"
                ></div>
              </div>
              <div 
                class="xai-row-val" 
                :style="{ color: shap.isPositive ? 'var(--danger)' : 'var(--success)' }"
              >
                {{ shap.isPositive ? '+' : '' }}{{ shap.val }}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.tab-nav {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;
  border-bottom: 1px solid var(--border);
  padding-bottom: 8px;
}

.tab-btn {
  flex: 1;
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid var(--border);
  color: var(--text-muted);
  font-family: inherit;
  font-size: 0.75rem;
  font-weight: 600;
  padding: 8px 12px;
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.2s ease;
}

.tab-btn:hover {
  background: rgba(255, 255, 255, 0.08);
  color: var(--text);
  border-color: rgba(255,255,255,0.2);
}

.tab-btn.active {
  background: rgba(0, 212, 255, 0.1);
  border-color: var(--accent);
  color: var(--accent);
  box-shadow: 0 0 8px rgba(0, 212, 255, 0.15);
}

.xai-container {
  background: rgba(0, 0, 0, 0.2);
  border: 1px solid var(--border);
  border-radius: 6px;
  padding: 16px;
  min-height: 250px;
}

.xai-loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 200px;
  color: var(--text-muted);
  gap: 12px;
  font-size: 0.8rem;
}

.spinner {
  width: 24px;
  height: 24px;
  border: 2px solid rgba(255, 255, 255, 0.1);
  border-top-color: var(--accent);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.xai-empty {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 200px;
  color: var(--text-muted);
  text-align: center;
  font-size: 0.8rem;
}

.xai-title {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 0.85rem;
  font-weight: 700;
  color: var(--text);
  margin-bottom: 4px;
}

.xai-badge {
  font-size: 0.65rem;
  background: rgba(255, 255, 255, 0.07);
  padding: 2px 6px;
  border-radius: 4px;
  border: 1px solid var(--border);
  color: var(--text-muted);
}

.xai-desc {
  font-size: 0.7rem;
  color: var(--text-muted);
  margin-bottom: 12px;
  line-height: 1.3;
}

.xai-row {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 8px;
  font-size: 0.72rem;
}

.xai-row-label {
  width: 140px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  color: var(--text);
}

.xai-bar-wrap {
  flex: 1;
  background: rgba(255, 255, 255, 0.05);
  height: 8px;
  border-radius: 4px;
  overflow: hidden;
}

.xai-bar-fill {
  height: 100%;
  border-radius: 4px;
  transition: width 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.xai-row-val {
  width: 50px;
  text-align: right;
  font-weight: 700;
  font-family: monospace;
}
</style>
