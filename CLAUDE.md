# ForgePulse v3 — XAI Destekli Plansız Duruş Tahmini

Her makine için **önümüzdeki 8 saatte** plansız duruş riskini (0–100) tahmin eder, riski yükselten **3 nedeni** SHAP ile gösterir, dil modeliyle Türkçe öneriye çevirir; **son karar bakım mühendisinde** (Onayla → mock SAP bildirimi).

Ürün kapsamı ve KPI'lar için tek doğruluk kaynağı yerel ürün dokümanıdır (repoda tutulmaz). Kod ile o doküman çelişirse dokümana uy ya da çelişkiyi kullanıcıya söyle. Arayüz bilinçli olarak **Nuxt (Vue)**.

## Değişmez kurallar

- **Dil modeline ham kayıt gitmez.** LLM'e yalnızca anonim faktör özeti gider (makine tipi, skor, 3 faktör adı + yön + büyüklük, sentetik benzer bildirim özeti). Makine seri no, operatör adı, sicil, ham zaman serisi gönderilmez. Bu kuralı `backend/services/narrate.py` içinde tek yerde uygula.
- **LLM çağrısı yalnızca backend'den**, LiteLLM üzerinden. Tarayıcıda API anahtarı yok. Groq'ta üç açık ağırlıklı model sırayla denenir (`LLM_MODELS`: Qwen 3.8 27B → GPT OSS 20B → GPT OSS 120B; sıra `reports/llm_comparison.json` ölçümüne dayanır). Endpoint `LLM_API_BASE` ile değişir; kod değişmez.
- LLM başarısız/yavaşsa (`LLM_TIMEOUT_S`) **önbellek → deterministik Türkçe şablon** yedeği. Demo hiçbir zaman LLM'e bağımlı kalmaz.
- Sistem **kendi başına** SAP'ye yazmaz, hat durdurmaz. Her yazma işlemi açık bir insan onayından sonra.
- Kişisel alan (operatör adı, sicil no) veri modeline hiç girmez.
- Tahmin modeli CPU'da çalışır (LightGBM); GPU varsayımı yapma.
- KPI ve maliyet rakamları **hedef**tir; UI ve dokümanda "sonuç" gibi sunma. Sentetik veri sonuçlarını "sentetik" etiketiyle göster.

## Yapı

```
simulator/   20 makine × 12 ay saatlik MES/SAP verisi; enjekte desenler + "doğru neden" etiketi
ml/          özellik üretimi (24 sa pencere), LightGBM, zaman sıralı backtest, baz çizgisi, SHAP değerlendirme
backend/     FastAPI · adapters/ (MESAdapter, SAPAdapter → CSV/Mock) · services/ (risk, explain, narrate, decisions) · db/
frontend/    Nuxt 4 + Nuxt UI v4, PWA, Türkçe arayüz
```

MES/SAP erişimi **yalnızca adapter arayüzü** üzerinden. Yeni tesis = yeni adapter; çekirdek değişmez.

## Arayüz kuralları

- **Beyaz zemin, siyah yazı ve siyah birincil düğme** (kullanıcı isteği). Renk yalnızca risk rozetinde (kritik kırmızı, yüksek turuncu, izle sarı; normal gri). Koyu mod isteğe bağlı.
- Dokunma hedefi en az 48px (UButton için `app.config.ts` içinde global), birincil eylemler 64px. Saha ekranlarında yazı girişi yok (Reddet = 3 hazır neden).
- Risk asla yalnız renkle verilmez: renk + ikon + metin ("KRİTİK 87").
- Ekranlar: `/` risk listesi (en riskli 5) · `/makine/[id]` kart detayı · `/sonuc/[id]` onay sonucu · `/pano` masaüstü KPI panosu.
- Tüm kullanıcı metinleri Türkçe.

## Skill kullanımı

| İş | Skill |
|---|---|
| Vue bileşen/composable | `vue-best-practices` |
| Nuxt yapı, routing, `useFetch`, ayar | `nuxt` (Nuxt 5 tabanlı; proje 4.x — farkı gözet) |
| Bileşen, tema, renk | `nuxt-ui` + `nuxt-ui` MCP sunucusu (bileşen API'si için önce MCP'ye sor) |
| Görsel kimlik, tipografi | `frontend-design` |
| WCAG, kontrast, hedef boyutu | `accessibility` |
| FastAPI rota, Pydantic, Depends | `fastapi` |
| `compose.yaml` | `docker-compose-patterns` |
| Adapter/seam tasarımı | `codebase-design` |
| Uygulamayı açıp uçtan uca test, ekran görüntüsü | `agent-browser`, `run` |
| Grafik (SHAP çubuğu, risk trendi, KPI) | `dataviz` |
| Faz sonu kontrol | `code-review`, `security-review` (özellikle "LLM'e ham veri gitmiyor") |

## Ortam

- Gizli anahtarlar `.env` içinde (gitignore'da). Şablon: `.env.example`. `.env`'i asla commit etme, içeriğini yazdırma.
- Eski v2.0 (AI4I + XGBoost + Flask) git geçmişinde (`f4a74cb`); yeni yapı onun üzerine değil, yerine kurulur.
- `docker compose up --build`: api (FastAPI, ilk açılışta veri+model üretir) + web (Nuxt). Bu makinede Docker yok; compose henüz gerçek bir derlemeyle denenmedi.
