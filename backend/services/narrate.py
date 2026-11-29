"""Faktörleri sahadaki kullanıcının anlayacağı Türkçe bir öneriye çevirir.

GÜVENLİK KURALI (tek uygulama noktası): dil modeline YALNIZCA `FactorSummary` gider.
- Makine kimliği, hat adı, seri no, operatör bilgisi, ham zaman serisi GÖNDERİLMEZ.
- Model / endpoint `.env` ile değişir (LiteLLM): MVP'de bulut API, canlıda şirket içi vLLM/Ollama.
- LLM yavaş/erişilemezse: önbellek → deterministik şablon. Demo LLM'e bağımlı değildir.
"""

from __future__ import annotations

import logging
import os

import litellm
from pydantic import BaseModel
from sqlmodel import Session

from backend.config import get_settings
from backend.db import NarrativeCache, engine

log = logging.getLogger(__name__)
litellm.suppress_debug_info = True


class FactorItem(BaseModel):
    ad: str
    deger: str
    normal: str


class FactorSummary(BaseModel):
    """Dışarı çıkan tek veri yapısı: anonim, toplulaştırılmış, kimliksiz."""

    makine_tipi: str
    risk_skoru: int
    ufuk_saat: int
    faktorler: list[FactorItem]
    onerilen_is: str
    benzer_gecmis_isler: list[str]


SYSTEM_PROMPT = (
    "Bir fabrikada bakım mühendisine kısa uyarı notu yazıyorsun. Yalnızca verilen faktörleri kullan; "
    "sayı, parça adı veya neden uydurma. En fazla 2 cümle, toplam 45 kelimeyi geçme. "
    "1. cümle: riskin neden yükseldiği (en önemli 2 faktör, değerleriyle). "
    "2. cümle: ne kontrol edilmeli (önerilen iş; benzer geçmiş işler varsa kısaca an). "
    "Sade Türkçe, emir kipi değil öneri dili, emoji ve madde işareti yok."
)


def _user_prompt(s: FactorSummary) -> str:
    lines = [f"Makine tipi: {s.makine_tipi}", f"Önümüzdeki {s.ufuk_saat} saat için risk skoru: {s.risk_skoru}/100",
             "Riski yükselten faktörler:"]
    lines += [f"- {f.ad}: {f.deger} (normal: {f.normal})" for f in s.faktorler]
    lines.append(f"Önerilen iş: {s.onerilen_is}")
    if s.benzer_gecmis_isler:
        lines.append("Bu makine tipinde benzer geçmiş işler: " + "; ".join(s.benzer_gecmis_isler))
    return "\n".join(lines)


def template_text(s: FactorSummary) -> str:
    f = s.faktorler
    if not f:
        return f"Risk skoru {s.risk_skoru}. Belirgin bir neden yok; {s.onerilen_is.lower()}."
    why = f"{f[0].ad.split(' (')[0]} {f[0].deger}"
    if len(f) > 1:
        why += f", {f[1].ad.split(' (')[0].lower()} {f[1].deger}"
    past = f" Benzer durumda geçmişte: {s.benzer_gecmis_isler[0].lower()}." if s.benzer_gecmis_isler else ""
    return f"Risk yükseliyor: {why}. Önerimiz: {s.onerilen_is.lower()}.{past}"


MODEL_LABELS = {
    "openai/gpt-oss-120b": "GPT OSS 120B",
    "openai/gpt-oss-20b": "GPT OSS 20B",
    "qwen/qwen3.8-27b": "Qwen 3.8 27B",
}
_NEEDS_KEY = {"groq": "GROQ_API_KEY", "openai": "OPENAI_API_KEY", "gemini": "GEMINI_API_KEY"}


def model_label(model: str) -> str:
    name = model.split("/", 1)[1] if "/" in model else model
    return MODEL_LABELS.get(name, name)


def _usable(model: str) -> bool:
    provider = model.split("/", 1)[0]
    return provider not in _NEEDS_KEY or bool(os.getenv(_NEEDS_KEY[provider]))


def active_models() -> list[str]:
    return [m for m in get_settings().llm_models if _usable(m)]


def llm_enabled() -> bool:
    return bool(active_models())


def _reasoning_args(model: str) -> dict:
    """Akıl yürüten modellerde düşünme payını kıs: kısa uyarı notu için gerekmez, gecikmeyi artırır."""
    if "gpt-oss" in model:
        return {"reasoning_effort": "low"}
    if "qwen3" in model:
        return {"reasoning_effort": "none"}
    return {}


def narrate(cache_key: str, summary: FactorSummary) -> tuple[str, str, str | None]:
    """(metin, kaynak, model) döner; kaynak ∈ {llm, onbellek, sablon}. Modeller sırayla denenir."""
    with Session(engine) as s:
        hit = s.get(NarrativeCache, cache_key)
        if hit:
            return hit.text, "onbellek", hit.model

    cfg = get_settings()
    for model in active_models():
        try:
            resp = litellm.completion(
                model=model,
                api_base=cfg.llm_api_base,
                messages=[{"role": "system", "content": SYSTEM_PROMPT},
                          {"role": "user", "content": _user_prompt(summary)}],
                temperature=0.2,
                max_tokens=600,
                timeout=cfg.llm_timeout_s,
                **_reasoning_args(model),
            )
            text = (resp.choices[0].message.content or "").strip().replace("\u202f", " ")
            if text:
                with Session(engine) as s:  # yalnızca LLM çıktısı önbelleğe alınır
                    s.merge(NarrativeCache(key=cache_key, text=text, source="llm", model=model_label(model)))
                    s.commit()
                return text, "llm", model_label(model)
        except Exception as e:  # ağ, kota, zaman aşımı: sıradaki modele geç
            log.warning("LLM %s kullanılamadı (%s), sıradakine geçiliyor", model, type(e).__name__)
    return template_text(summary), "sablon", None
