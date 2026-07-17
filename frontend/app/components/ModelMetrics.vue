<script setup lang="ts">
const { modelInfo, modelExplanations, fetchSingleExplanation, API } = usePrediction()

const getMetricsList = computed(() => {
  if (!modelInfo.value) return []
  const metrics = modelInfo.value.metrics
  const best = modelInfo.value.best_model
  return Object.entries(metrics).map(([name, met]) => ({
    name,
    accuracy: met.accuracy,
    f1: met.f1,
    auc: met.auc,
    isBest: name === best
  }))
})
</script>

<template>
  <div v-if="modelInfo" class="section" id="sec-models" style="animation-delay: 0.1s">
    <div class="section-title">📊 Model Eğitim Sonuçları</div>
    <div class="section-sub">3 model karşılaştırması — en iyi model aktif kullanılır</div>
    
    <div class="model-cards">
      <div 
        v-for="m in getMetricsList" 
        :key="m.name" 
        :class="['card', 'model-card', { best: m.isBest }]"
      >
        <div v-if="m.isBest" class="mc-best">⭐ Aktif Model</div>
        <div class="mc-name">{{ m.name }}</div>
        <div class="mc-metrics">
          <div class="mc-metric">
            <div class="val">{{ (m.accuracy * 100).toFixed(1) }}</div>
            <div class="lbl">Accuracy</div>
          </div>
          <div class="mc-metric">
            <div class="val">{{ (m.f1 * 100).toFixed(1) }}</div>
            <div class="lbl">F1</div>
          </div>
          <div class="mc-metric">
            <div class="val">{{ (m.auc * 100).toFixed(1) }}</div>
            <div class="lbl">AUC</div>
          </div>
        </div>
        
        <div class="mc-explain">
          <div class="mc-explain-title">💬 Ne Anlama Geliyor?</div>
          <button 
            class="mc-refresh" 
            @click="fetchSingleExplanation(m.name)" 
            title="Yenile"
          >
            🔄 Yenile
          </button>
          
          <div :class="['mc-explain-box', { loaded: !modelExplanations[m.name]?.loading }]">
            <div v-if="modelExplanations[m.name]?.loading" class="mc-explain-loading">
              <span class="mini-spin"></span>Analiz ediliyor...
            </div>
            <div v-else>
              {{ modelExplanations[m.name]?.text || 'Açıklama yüklenemedi' }}
            </div>
          </div>
        </div>
      </div>
    </div>
    
    <img 
      class="chart-img" 
      :src="`${API}/api/chart`" 
      alt="Model Comparison"
    />
  </div>
</template>
