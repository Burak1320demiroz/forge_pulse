# ForgePulse · Neden Durur?

**Açıklanabilir plansız duruş tahmini.** Her makine için önümüzdeki 8 saatte plansız duruş riskini 0–100 arası bir skorla verir. Riski yükselten 3 nedeni SHAP ile gösterir ve bunları dil modeliyle sahadaki kullanıcının anlayacağı bir öneriye çevirir. **Son karar bakım mühendisindedir:** Onayla'ya basarsa SAP'de bakım bildirimi açılır, Reddet'e basarsa ret nedeni modele geri bildirim olarak döner.

> Tüm veri **sentetiktir**. Aşağıdaki rakamlar geçmişe dönük testten gelir ve gerçek tesis performansını kanıtlamaz.

## Akış

```
MES (duruş, çevrim, sayaç, sensör) ┐
                                    ├─► son 24 sa özellik ─► LightGBM (CPU) ─► risk 0–100
SAP PM (bakım geçmişi, bildirimler) ┘                            │
                                                                 ▼
                                    TreeSHAP: riski yükselten ilk 3 faktör
                                                                 │
   yalnızca anonim faktör özeti ──► LiteLLM ──► Qwen 3.8 27B → GPT OSS 20B → GPT OSS 120B → şablon
                                                                 │
                         Saha ekranı: Onayla ─► SAP bildirimi + amire haber · Reddet ─► 3 hazır neden
```

## Geçmişe dönük test (sentetik veri, Ekim–Kasım 2026, 58 duruş)

| Ölçüt | Model | Klasik eşik alarmı | Hedef |
|---|---|---|---|
| Duruşu 8 saat önceden yakalama | **%71** (öncül belirtisi olanlarda %82) | %66 | ≥ %70 |
| Yanlış alarm (makine başına haftada) | **0,92** | 0,61 | ≤ 1 |
| Haftada 0,25 yanlış alarm düzeyinde yakalama | **%59** | %19 | — |
| SHAP'ın ilk 3 faktöründe doğru neden | **%100** (ilk sırada %93, n=41) | — | — |
| Medyan erken uyarı süresi | 8 saat | 7 saat | — |

Desenleri simülatöre biz eklediğimiz için her duruşun "doğru nedeni" bilinir. SHAP'ın bu nedeni bulup bulmadığını bu sayede ölçebiliyoruz. Ani elektrik arızalarının öncü belirtisi yoktur; model bunları bilerek kaçırır.

### Dil modeli kıyası (`uv run python -m scripts.compare_llms`, 5 demo uyarısı × 3 tekrar)

| Model (Groq) | Medyan gecikme | Uydurma sayı yok | ≤ 45 kelime | Not |
|---|---|---|---|---|
| **Qwen 3.8 27B** (1. sıra) | 0,35 sn | %100 | %100 | en hızlı |
| **GPT OSS 20B** (2. sıra) | 0,48 sn | %100 | %100 | 16 GB belleğe sığar, şirket içi aday |
| **GPT OSS 120B** (3. sıra) | 1,05 sn | %92 | %100 | ücretsiz kotada 2 kez hız sınırına takıldı |

## Değişmez kurallar

- **Dil modeline ham kayıt gitmez.** Giden tek veri `FactorSummary`'dir: makine tipi, skor, 3 faktör, önerilen iş. Makine kimliği, hat ve kişi bilgisi gönderilmez. Kural tek bir yerde uygulanır: `backend/services/narrate.py`. Arayüzde "Dil modeline giden veri" bölümünde birebir görünür.
- **LLM yalnızca backend'den çağrılır.** Tarayıcıda API anahtarı yoktur. MVP'de Groq üzerinde üç açık ağırlıklı model sırayla denenir; hepsi düşerse şablon metin devreye girer. Canlıda aynı modeller şirket içi Ollama/vLLM'de çalışır; yalnızca `LLM_MODELS` ve `LLM_API_BASE` değişir.
- **SAP'ye yazma yalnızca insan onayından sonra yapılır.** Aynı uyarıya ikinci kayıt açılmaz.
- **Risk hiçbir zaman yalnızca renkle gösterilmez:** renk, ikon ve metin birlikte kullanılır. Düğmeler 64 px boyutundadır ve sahada yazı girişi yoktur.

Bu kuralların hepsi `tests/test_api.py` ile test edilir.

## Çalıştırma

**Docker ile:** `docker compose up --build` → arayüz http://localhost:3000 · API http://localhost:8000/docs (ilk açılışta veri ve model üretimi ~30 sn sürer).

**Yerelde:** Gerekenler: [uv](https://docs.astral.sh/uv/) ve Node 22+.

```bash
cp .env.example .env              # isteğe bağlı: GROQ_API_KEY ekleyin (yoksa şablon metin kullanılır)
uv sync
uv run python -m simulator.generate   # 20 makine × 12 ay sentetik MES/SAP verisi
uv run python -m ml.train             # model + geçmişe dönük test (models/report.json)
uv run fastapi dev                    # API → http://localhost:8000/docs
cd frontend && npm install && npm run dev   # arayüz → http://localhost:3000
uv run pytest -q                      # değişmez kuralların testleri
```

**Demo:** Uygulama 24 Ekim 2026 12:00'de açılır. Ekranda üç uyarı görünür:

| Makine | Risk | Arkasındaki durum | Demoda gösterir |
|---|---|---|---|
| M15 | 93 | Geciken bakım; 2 saat sonra gerçekten duruyor | **Onayla** |
| M09 | 78 | Gerçek bir duruş yok, yanlış alarm | **Reddet** |
| M02 | 65 | Aşırı ısınma; 8 saat sonra duruyor | — |

Pano ekranındaki "Sonraki vardiya" düğmesiyle zaman ilerletilir.

## Ekranlar

| Yol | Kullanıcı | İçerik |
|---|---|---|
| `/` | Bakım teknisyeni (telefon) | En riskli 5 makine; risk renk, ikon ve metinle |
| `/makine/[id]` | Bakım mühendisi | 3 neden, Türkçe öneri, benzer SAP kayıtları, 48 saatlik trend, sesli okuma, Onayla/Reddet |
| `/sonuc/[id]` | Bakım mühendisi | SAP bildirim numarası, amire bildirim, uyarıdan karara geçen süre |
| `/pano` | Vardiya amiri (masaüstü) | Filo ısı haritası, KPI'lar hedefe karşı, model ile eşik alarmının kıyası |

## Yapı

```
simulator/   20 makine × 12 ay saatlik MES/SAP verisi; bilinen bozulma desenleri ve doğru neden etiketi
ml/          24 saatlik pencereden özellik, LightGBM, zaman sıralı bölme, olay bazlı değerlendirme, baz çizgisi
backend/     FastAPI · adapters/ (MESAdapter, SAPAdapter → SimMES, MockSAP) · services/ (risk, narrate) · SQLModel
frontend/    Nuxt 4 + Nuxt UI 4 · açık tema · Barlow · Türkçe arayüz
```

Yeni tesis için yeni bir adapter yazmak yeterlidir; çekirdek kod değişmez. Canlı ortamda: MES veritabanı adapter'ı, SAP PM OData/BAPI adapter'ı, PostgreSQL (`DATABASE_URL`) ve şirket içi dil modeli (`LLM_MODEL=ollama/...`).

## Kapsam dışı (prototip)

Gerçek SAP'ye yazma, otomatik hat durdurma, kamera/görüntü işleme, SSO/yetkilendirme, otomatik yeniden eğitim hattı. PostgreSQL (prototipte SQLite) ve PWA push bildirimi sonraki adımlardır.
