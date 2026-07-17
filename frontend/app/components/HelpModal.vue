<script setup lang="ts">
const { showHelpModal, API } = usePrediction()
</script>

<template>
  <div 
    :class="['modal-bg', { active: showHelpModal }]" 
    @click.self="showHelpModal = false"
  >
    <div class="modal-box">
      <div class="modal-top">
        <h2>ForgePulse — Yardım & Dokümantasyon</h2>
        <button class="modal-close" @click="showHelpModal = false">✕</button>
      </div>
      
      <div class="modal-body">
        <div class="modal-img">
          <img :src="API + '/media/image1.png'" alt="Overview" />
        </div>
        
        <div class="modal-right">
          <h3>📄 AI4I 2020 Veri Seti Dökümanı</h3>
          <ClientOnly>
            <iframe 
              :src="API + '/media/AI4I_2020_Anatomy.pdf'" 
              width="100%" 
              height="350"
              style="border:1px solid var(--border); border-radius:6px"
            >
              PDF görüntülenemiyor, 
              <a :href="API + '/media/AI4I_2020_Anatomy.pdf'">buradan indir</a>
            </iframe>
          </ClientOnly>



          <h3>📊 ai4i2020.csv Hakkında</h3>
          <p>
            Kaynaklardaki .csv dosyası olan ai4i2020.csv, veri setinin ana tablosunu oluşturur. 
            Her satır, bir makinede gerçekleşen tek bir üretim işlemini ve o anki sensör ölçümlerini temsil eder.
          </p>

          <h3>Değişkenler</h3>
          <ol class="help-list">
            <li><strong>UID</strong> — Benzersiz sıra numarası</li>
            <li><strong>Product ID</strong> — Ürün kodu (Örn: H29432)</li>
            <li><strong>Type</strong> — Kalite tipi: L Düşük / M Orta / H Yüksek</li>
            <li><strong>Air Temperature [K]</strong> — Ortam sıcaklığı (Kelvin)</li>
            <li><strong>Process Temperature [K]</strong> — Üretim sıcaklığı (Kelvin)</li>
            <li><strong>Rotational Speed [rpm]</strong> — Devir hızı</li>
            <li><strong>Torque [Nm]</strong> — Dönme kuvveti</li>
            <li><strong>Tool Wear [min]</strong> — Takım kullanım süresi</li>
            <li><strong>Machine Failure</strong> — 0=Normal / 1=Arıza</li>
            <li><strong>TWF</strong> — Takım Aşınması Hatası</li>
            <li><strong>HDF</strong> — Isı Dağılımı Hatası</li>
            <li><strong>PWF</strong> — Güç Hatası</li>
            <li><strong>OSF</strong> — Aşırı Yüklenme Hatası</li>
            <li><strong>RNF</strong> — Rastgele Hata</li>
          </ol>

          <h3>Örnek Satır — Normal</h3>
          <div class="code-block">19, H29432, H, 298.8, 309.2, 1306, 54.5, 50, 0, 0,0,0,0,0</div>

          <h3>Örnek Satır — Arızalı (PWF)</h3>
          <div class="code-block">51, L47230, L, 298.9, 309.1, 2861, 4.6, 143, 1, 0,0,1,0,0</div>
        </div>
      </div>
    </div>
  </div>
</template>
