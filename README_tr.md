# 🏭 ForgePulse — Endüstriyel Dijital İkiz ve xAI Platformu

[🇬🇧 Click here for English README](README.md)

<p align="center">
  <em>Kestirimci bakım (predictive maintenance) için uçtan uca bir Makine Öğrenmesi Mühendisliği (MLE) boru hattı (pipeline). <strong>XGBoost</strong>, <strong>Explainable AI (LIME & SHAP)</strong> ve <strong>Groq LLaMA 4</strong> ile güçlendirilmiş, makine arızası tahmininde <strong>%97.3 AUC</strong> başarısı.</em>
</p>

---

## 🏗️ Mimari & Mühendislik Vizyonu

**ForgePulse**, production-grade (canlı ortama hazır) bir kestirimci bakım ekosistemi olarak tasarlanmıştır. Ham sensör telemetrisini aksiyona dönüştürülebilir zekaya dönüştürerek **Model Eğitimi, Deployment (Dağıtım) ve Açıklanabilirlik (xAI)** alanlarındaki en iyi pratikleri (best practices) sergiler.

![ForgePulse Dashboard Overview](media/image1.png)

### Temel Mühendislik Özellikleri:
- **Decoupled (Ayrıştırılmış) Servis Mimarisi:** Dockerize edilmiş Flask REST API'yi tüketen modern bir Nuxt 3 (Vue) SPA (Tek Sayfalı Uygulama) arayüzü.
- **Model Açıklanabilirliği (xAI):** Kara kutu (black-box) tahminler ile operatör güveni arasındaki boşluğu dolduran, LIME ve SHAP kullanarak gerçek zamanlı (real-time) çıkarım (inference) yorumlaması.
- **Üretken Yapay Zeka (Generative AI) Entegrasyonu:** Karmaşık olasılıkları mühendislik direktiflerine çevirmek için Groq LLaMA 4 üzerinden düşük gecikmeli (low-latency) prompt orkestrasyonu.

---

## 📊 Veri Mühendisliği & Ön İşleme (Data Engineering & Preprocessing)

Model, endüstriyel freze (milling) makinesi telemetrisinin 10.000 veri noktasını temsil eden **UCI Machine Learning AI4I 2020** veri seti üzerinde eğitilmiştir.

### Özellik Mühendisliği (Feature Engineering) Boru Hattı:
1. **Categorical Encoding:** `Type` değişkeni (L, M, H), malzeme kalitesine karşılık gelen sıralı (ordinal) sayısal ağırlıklara eşlenmiştir.
2. **Boyut İndirgeme (Dimensionality Reduction):** Tahmin gücü olmayan tanımlayıcılar (`UDI`, `Product ID`), veri sızıntısını (data leakage) önlemek için veri setinden çıkarılmıştır.
3. **Ölçeklendirme (Scaling):** Sürekli değişkenler, farklı büyüklüklere sahip özellikler (ör. RPM vs. Sıcaklık) arasında düzgün bir gradyan inişi (gradient descent) ve mesafe hesabı sağlamak için `StandardScaler` kullanılarak standartlaştırılmıştır.
4. **Hedef Değişken Analizi (Target Variable Analysis):** `Machine failure` (Makine arızası) hedef değişkeni ciddi bir sınıf dengesizliği (class imbalance - %3.39 arıza oranı) sergiler. Bu nedenle saf doğruluk (accuracy) yerine F1-Score ve ROC-AUC gibi özel metrik değerlendirmeleri zorunlu kılınmıştır.

---

## 🧠 Makine Öğrenmesi Motoru (ML Engine)

Üç temel model (Logistic Regression, Random Forest, XGBoost) değerlendirilmiştir. Doğrusal olmayan ilişkileri işleme yeteneği ve yerleşik (built-in) regularizasyon (düzenlileştirme) yapısı nedeniyle **XGBoost** production modeli olarak seçilmiştir.

### Performans Metrikleri (XGBoost)
| Metrik | Skor | ML Mühendislik Bağlamı |
|---|---|---|
| **Accuracy (Doğruluk)** | **%98.70** | Temel doğruluk seviyesi, ancak sınıf dengesizliğinden dolayı tek başına yanıltıcıdır. |
| **Precision (Kesinlik)** | **%88.89** | Pozitif tahminlerde yüksek güvenilirlik (yanlış alarmları/gereksiz duruşları minimize eder). |
| **Recall (Duyarlılık)** | **%70.59** | Gerçek arızaları yakalama konusunda kabul edilebilir hassasiyet; eşik değeri (threshold) ayarlanarak optimize edilebilir. |
| **F1 Score** | **%78.69** | Modelin dengesiz hedef değişkene karşı direncini (resilience) kanıtlayan harmonik ortalama. |
| **ROC-AUC** | **%97.27** | Nominal ve arızalı durumlar arasında olağanüstü ayrıştırılabilirlik (separability). |

### Explainable AI (xAI) Pipeline 🧠✨
Kara kutu modelleri, güvenlik açısından kritik endüstriyel ortamlarda kabul edilemez. ForgePulse, bu sorunu çözmek için özel bir **xAI Diagnostics Layer (Açıklanabilirlik Katmanı)** uygular:

![xAI Dashboard - LIME and SHAP Visualization](media/xai_dashboard.png)

- **Local Interpretable Model-agnostic Explanations (LIME):** 
  Doğrusal bir vekil model (surrogate model) eğitmek için, çıkarım (inference) noktası etrafında sentetik komşuluk verileri üretir. Kesin karar kuralları (ör. `Tork [Nm] > 46.80`) ve bunların ayrık olasılıksal ağırlıklarını çıktı olarak verir.
- **SHapley Additive exPlanations (SHAP):** 
  Her bir özelliğin tam marjinal katkısını hesaplamak için Oyun Teorisi'nden (Game Theory) yararlanır. Flask API, beklenen taban (baseline) riskten tam matematiksel sapmayı oluşturmak için, gerçek zamanlı Shapley değerlerini bir arka plan veri setine karşı `KernelExplainer` aracılığıyla hesaplar.

---

## ⚙️ Sistem Mimarisi & MLOps

```mermaid
graph TD;
    Client[Nuxt 3 SPA] -->|HTTP POST /api/predict| API[Flask REST API];
    Client -->|HTTP POST /api/explain| API;
    API --> Model[XGBoost Booster];
    API --> Scaler[StandardScaler];
    API --> Explainer[LIME & SHAP Explainers];
    Client -->|LLaMA 4 System Prompts| Groq[Groq API];
    
    subgraph Docker Infrastructure
    API
    end
```

### Artifact Yönetimi (Artifact Management)
Eğitim betiği (`tahmin.py`), sonlandırılmış pipeline artifact'lerini `joblib` kullanarak serileştirir:
- `best_model.pkl`: Derlenmiş (compiled) XGBoost booster'ı.
- `scaler.pkl`: Eğitilmiş (fitted) ön işleme (preprocessing) ölçeklendiricisi.
- `model_info.json`: Çıkarılan veri seti istatistikleri ve optimal çalışma sınırları.

---

## 🚀 Hızlı Başlangıç (Dockerized Deployment)

Repository, anında CI/CD dağıtımı veya lokal testler için tamamen Dockerize edilmiştir.

### 1. Docker Compose ile Başlat (Önerilen) 🐳
Docker'ın kurulu olduğundan emin olun, ardından konteynerleri inşa edin ve ayağa kaldırın:
```bash
docker compose up -d --build
```
- **Nuxt Dashboard (Arayüz):** `http://localhost:3000`
- **Flask Backend API:** `http://localhost:5000`

### 2. Manuel Kurulum
Eğer projeyi (stack) yerel (native) olarak çalıştırmayı tercih ederseniz:

**Backend:**
```bash
pip install -r requirements.txt
python tahmin.py  # .pkl artifact'lerini üretir
python app.py     # API'yi 5000 portunda başlatır
```
**Frontend:**
```bash
cd frontend
npm install
npm run dev       # Geliştirme (dev) sunucusunu başlatır
```

*(Not: Üretken (generative) mühendislik içgörülerini etkinleştirmek için, UI (arayüz) üst kısmından geçerli bir `GROQ_API_KEY` giriniz).*

---

<p align="center">
  <strong>ForgePulse Digital Twin MVP</strong> · Veri Mühendisleri ve ML Pratisyenleri İçin Tasarlandı
</p>
