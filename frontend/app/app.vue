<script setup lang="ts">
import { ref, onMounted } from 'vue'

const {
  isOnline,
  isBackendLoading,
  modelInfo,
  showHelpModal,
  groqApiKey,
  setApiKey,
  initProject
} = usePrediction()

const apiKeyInput = ref('')

onMounted(async () => {
  await initProject()
  apiKeyInput.value = groqApiKey.value
})

const getModelStatusText = computed(() => {
  if (isBackendLoading.value) return 'Yükleniyor...'
  if (!isOnline.value) return 'Bağlantı Yok'
  if (modelInfo.value) {
    const best = modelInfo.value.best_model
    const bestMet = modelInfo.value.metrics[best]
    return `Model: ${best} | AUC: ${bestMet.auc.toFixed(2)}`
  }
  return 'Hazır'
})
</script>

<template>
  <div>
    <!-- ERROR BANNER -->
    <div 
      v-if="!isOnline && !isBackendLoading" 
      class="error-banner" 
      style="display: block"
    >
      ⚠️ Backend bağlantısı yok — <code>python app.py</code> çalıştırın
    </div>
    
    <!-- HEADER -->
    <div class="header">
      <div class="header-left">
        <h1>ForgePulse</h1>
        <span>Digital Twin MVP</span>
      </div>
      <div class="header-right">
        <!-- Groq API Key Input -->
        <input 
          v-model="apiKeyInput" 
          type="password"
          placeholder="Groq API Key girin..." 
          style="background: rgba(0,0,0,0.3); border: 1px solid var(--border); color: #fff; padding: 4px 8px; border-radius: 4px; font-family: inherit; font-size: 0.7rem; width: 160px"
          @change="setApiKey(apiKeyInput)"
        />
        
        <div class="model-status">
          <span 
            class="dot" 
            :style="{ background: isOnline ? 'var(--success)' : 'var(--danger)', boxShadow: isOnline ? '0 0 6px var(--success)' : '0 0 6px var(--danger)' }"
          ></span>
          <span>{{ getModelStatusText }}</span>
        </div>
        
        <span :class="['backend-badge', { offline: !isOnline }]">
          {{ isOnline ? 'Online' : 'Offline' }}
        </span>
        
        <button class="btn-help" @click="showHelpModal = true">
          ❓ Yardım
        </button>
      </div>
    </div>
    
    <div class="container">
      <!-- BÖLÜM 1: MODEL SONUÇLARI -->
      <ModelMetrics />
      
      <!-- BÖLÜM 2: TAHMİN PANELİ -->
      <div class="section" id="sec-predict" style="animation-delay: 0.2s">
        <div class="section-title">🔮 Arıza Tahmin Simülatörü</div>
        <div class="section-sub">Parametreleri ayarlayın veya hazır senaryo seçin</div>
        <div class="pred-grid">
          <PredictionSimulator />
          <ResultPanel />
        </div>
      </div>
      
      <!-- BÖLÜM 3: SENARYOLAR -->
      <Scenarios />
      
      <!-- BÖLÜM 4: OPTİMİZASYON -->
      <OptimizationGuide />
      
      <!-- BÖLÜM 5: VERİ TABLOSU -->
      <DataTable />
    </div>
    
    <div class="footer">
      ForgePulse Digital Twin MVP · Powered by Groq + Scikit-Learn + XGBoost
    </div>
    
    <!-- HELP MODAL -->
    <HelpModal />
  </div>
</template>
