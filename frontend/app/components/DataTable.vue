<script setup lang="ts">
import { ref, computed } from 'vue'

const { dataset, modelInfo } = usePrediction()

const searchQuery = ref('')

const filteredDataset = computed(() => {
  const q = searchQuery.value.trim().toLowerCase()
  if (!q) return dataset.value
  return dataset.value.filter(d => 
    String(d.UDI).includes(q) || 
    d.Type.toLowerCase().includes(q)
  )
})

const datasetStats = computed(() => {
  if (!modelInfo.value || !modelInfo.value.dataset_stats) return { total: '?', rate: '?' }
  const ds = modelInfo.value.dataset_stats
  return {
    total: `${ds.total_rows || '?'} toplam kayıt`,
    rate: `Arıza: %${ds.failure_rate || '?'}`
  }
})
</script>

<template>
  <div class="section" style="animation-delay: 0.5s">
    <div class="section-title">🗄️ Ham Veri — İlk 200 Kayıt</div>
    <div class="tbl-header">
      <input 
        v-model="searchQuery" 
        class="tbl-search" 
        placeholder="UDI veya Type filtrele..."
      />
      <div class="tbl-stats">
        <span id="tbl-total">{{ datasetStats.total }}</span>
        <span class="badge badge-danger" id="tbl-fail-rate">{{ datasetStats.rate }}</span>
      </div>
    </div>
    
    <div class="tbl-wrap">
      <table>
        <thead>
          <tr>
            <th>UDI</th>
            <th>Type</th>
            <th>RPM</th>
            <th>Torque</th>
            <th>Tool Wear</th>
            <th>Air Temp</th>
            <th>Proc Temp</th>
            <th>Failure</th>
          </tr>
        </thead>
        <tbody id="tbl-body">
          <tr v-for="d in filteredDataset" :key="d.UDI">
            <td>{{ d.UDI }}</td>
            <td>
              <span :class="['badge', `badge-${d.Type}`]">{{ d.Type }}</span>
            </td>
            <td>{{ d['Rotational speed [rpm]'] }}</td>
            <td>{{ d['Torque [Nm]'] }}</td>
            <td>{{ d['Tool wear [min]'] }}</td>
            <td>{{ d['Air temperature [K]'] }}</td>
            <td>{{ d['Process temperature [K]'] }}</td>
            <td>
              <span v-if="d['Machine failure'] === 1" class="badge badge-danger">Arıza</span>
              <span v-else class="badge badge-success">Normal</span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
