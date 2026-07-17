<script setup lang="ts">
import { sliderDefs } from '~/utils/constants'

const { sliders, modelInfo, doPrediction, doAI, hasPredicted, groqApiKey } = usePrediction()

const isAiBtnDisabled = computed(() => {
  return !hasPredicted.value || !groqApiKey.value || groqApiKey.value.includes('BURAYA')
})

const getOptimalRange = (key: string) => {
  if (modelInfo.value && modelInfo.value.optimal_ranges && modelInfo.value.optimal_ranges[key]) {
    const o = modelInfo.value.optimal_ranges[key]
    return `Optimal: ${o.min} – ${o.max}`
  }
  return ''
}
</script>

<template>
  <div class="card">
    <div class="type-btns">
      <button 
        :class="['type-btn', { active: sliders.type === 'L' }]" 
        @click="sliders.type = 'L'"
      >
        L — Low
      </button>
      <button 
        :class="['type-btn', { active: sliders.type === 'M' }]" 
        @click="sliders.type = 'M'"
      >
        M — Medium
      </button>
      <button 
        :class="['type-btn', { active: sliders.type === 'H' }]" 
        @click="sliders.type = 'H'"
      >
        H — High
      </button>
    </div>
    
    <div id="sliders-wrap">
      <div v-for="s in sliderDefs" :key="s.id" class="slider-group">
        <div class="slider-header">
          <span class="label">{{ s.label }}</span>
          <span class="value">{{ sliders[s.id] }}</span>
        </div>
        <input 
          type="range" 
          v-model.number="sliders[s.id]" 
          :min="s.min" 
          :max="s.max" 
          :step="s.step"
        />
        <div class="slider-optimal">{{ getOptimalRange(s.key) }}</div>
        <div class="slider-impact">
          <span class="up">{{ s.up }}</span>
          <span class="down">{{ s.dn }}</span>
        </div>
      </div>
    </div>
    
    <button class="btn btn-predict" @click="doPrediction">🔮 Tahmin Et</button>
    <button 
      class="btn btn-ai" 
      :disabled="isAiBtnDisabled" 
      @click="doAI"
    >
      🤖 AI Analiz Et
    </button>
  </div>
</template>
