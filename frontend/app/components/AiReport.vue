<script setup lang="ts">
const { showAiReport, isAiLoading, aiReportText } = usePrediction()

interface ParsedReport {
  isValid: boolean
  risk: string
  actions: string[]
  comparison: string
  rawText: string
}

const parsedReport = computed<ParsedReport>(() => {
  const text = aiReportText.value
  if (!text) {
    return { isValid: false, risk: '', actions: [], comparison: '', rawText: '' }
  }

  const riskM = text.match(/\[R[İI]SK\]([\s\S]*?)\[AKS[İI]YON\]/i)
  const actM = text.match(/\[AKS[İI]YON\]([\s\S]*?)\[KAR[SŞ]ILA[SŞ]TIRMA\]/i)
  const cmpM = text.match(/\[KAR[SŞ]ILA[SŞ]TIRMA\]([\s\S]*?)$/i)

  if (riskM && actM && cmpM) {
    const actionsList = actM[1]
      .trim()
      .split('\n')
      .filter((l) => l.trim())
      .map((l) => l.replace(/^-\s*/, '').trim())

    return {
      isValid: true,
      risk: riskM[1].trim(),
      actions: actionsList,
      comparison: cmpM[1].trim(),
      rawText: ''
    }
  }

  return {
    isValid: false,
    risk: '',
    actions: [],
    comparison: '',
    rawText: text
  }
})
</script>

<template>
  <div 
    v-if="showAiReport" 
    class="llm-report" 
    style="display: block"
  >
    <div class="llm-hdr">
      <span class="llm-hdr-title">🤖 AI Mühendis Değerlendirmesi</span>
      <div class="llm-hdr-meta">
        <span class="llm-mbadge">LLaMA 4</span>
        <span class="llm-time">Az önce</span>
      </div>
    </div>
    
    <div 
      v-if="isAiLoading" 
      class="llm-loading" 
      style="display: flex"
    >
      <span class="spinner"></span>
      <div class="llm-loading-text">Groq LLaMA 4 analiz ediyor...</div>
    </div>
    
    <div 
      v-else 
      class="llm-body" 
      style="display: flex"
    >
      <template v-if="parsedReport.isValid">
        <div class="llm-sec sec-risk">
          <div class="llm-sec-title">🔴 RİSK DEĞERLENDİRMESİ</div>
          <div>{{ parsedReport.risk }}</div>
        </div>
        
        <div class="llm-sec sec-action">
          <div class="llm-sec-title">🔧 ÖNERİLEN AKSİYONLAR</div>
          <div 
            v-for="(item, idx) in parsedReport.actions" 
            :key="idx" 
            class="llm-item"
          >
            {{ item }}
          </div>
        </div>
        
        <div class="llm-sec sec-compare">
          <div class="llm-sec-title">📊 ORTALAMA İLE KARŞILAŞTIRMA</div>
          <div>{{ parsedReport.comparison }}</div>
        </div>
      </template>
      
      <div 
        v-else 
        style="white-space: pre-wrap; padding: 15px"
      >
        {{ parsedReport.rawText }}
      </div>
    </div>
    
    <div class="llm-ft">
      <span>Powered by Groq · LLaMA 4 Scout</span>
      <span class="warn">⚠️ Tahminler istatistiksel olup kesin bilgi içermez</span>
    </div>
  </div>
</template>
