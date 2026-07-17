<script setup lang="ts">
const { applyScenario, sliders } = usePrediction()

interface Scenario {
  icon: string
  title: string
  desc: string
  risk: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL'
  color: string
  type: string
  air: number
  proc: number
  rpm: number
  torque: number
  tool: number
}

const scenarios: Scenario[] = [
  { icon: '✅', title: 'Nominal Operasyon', desc: 'Tüm parametreler optimal aralıkta', risk: 'LOW', color: '#10b981', type: 'M', air: 300, proc: 310, rpm: 1500, torque: 40, tool: 50 },
  { icon: '🌡️', title: 'Yüksek Sıcaklık', desc: 'Sıcaklık üst limitlerde seyrediyor', risk: 'MEDIUM', color: '#f59e0b', type: 'M', air: 304, proc: 313, rpm: 1400, torque: 45, tool: 80 },
  { icon: '⚡', title: 'Aşırı Devir', desc: 'RPM kritik eşiğin üzerinde', risk: 'HIGH', color: '#f59e0b', type: 'L', air: 301, proc: 311, rpm: 2700, torque: 15, tool: 120 },
  { icon: '🔧', title: 'Takım Aşınması', desc: 'Takım ömrü kritik seviyede', risk: 'CRITICAL', color: '#ef4444', type: 'L', air: 302, proc: 312, rpm: 1300, torque: 65, tool: 220 },
  { icon: '💥', title: 'Çoklu Risk', desc: 'Birden fazla parametre alarm seviyesinde', risk: 'CRITICAL', color: '#ef4444', type: 'L', air: 304, proc: 314, rpm: 2500, torque: 68, tool: 200 },
  { icon: '🏭', title: 'Yüksek Kalite Üretim', desc: 'H tipi ürün, düşük yük koşulları', risk: 'LOW', color: '#10b981', type: 'H', air: 298, proc: 308, rpm: 1200, torque: 30, tool: 20 }
]

const getBadgeStyle = (risk: string, color: string) => {
  const bc = risk === 'LOW' ? 'rgba(16,185,129,.2)' : risk === 'MEDIUM' ? 'rgba(245,158,11,.2)' : 'rgba(239,68,68,.2)'
  return {
    background: bc,
    color: color
  }
}

// Active state checking
const isScenarioActive = (s: Scenario) => {
  return sliders.type === s.type &&
         sliders.air_temp === s.air &&
         sliders.process_temp === s.proc &&
         sliders.rpm === s.rpm &&
         sliders.torque === s.torque &&
         sliders.tool_wear === s.tool
}

const handleScenarioClick = (s: Scenario) => {
  applyScenario(s)
  
  // Smooth scroll to prediction simulator
  const el = document.getElementById('sec-predict')
  if (el) {
    el.scrollIntoView({ behavior: 'smooth' })
  }
}
</script>

<template>
  <div class="section" style="animation-delay: 0.3s">
    <div class="section-title">⚡ Hızlı Simülasyon Senaryoları</div>
    <div class="section-sub">Bir kartı seçin — değerler otomatik yüklenir, tahmin çalışır</div>
    
    <div class="sc-grid">
      <div 
        v-for="(s, idx) in scenarios" 
        :key="idx" 
        :class="['sc-card', 'card', { active: isScenarioActive(s) }]" 
        :style="{ borderLeft: `4px solid ${s.color}` }"
        @click="handleScenarioClick(s)"
      >
        <div class="sc-title">{{ s.icon }} {{ s.title }}</div>
        <div class="sc-desc">{{ s.desc }}</div>
        <div class="sc-badge" :style="getBadgeStyle(s.risk, s.color)">
          Beklenen: {{ s.risk }}
        </div>
      </div>
    </div>
  </div>
</template>
