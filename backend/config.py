from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


# Sırayla denenir: biri yanıt vermezse sıradaki. Sıra ölçüme dayanır (reports/llm_comparison.json):
# Qwen en hızlı ve sayı uydurmadı; 120B ücretsiz kotada hız sınırına takıldı. Üçü de açık ağırlıklı model; canlıda aynı modeller
# şirket içi vLLM/Ollama'da çalıştırılabilir (yalnızca LLM_MODELS ve LLM_API_BASE değişir).
DEFAULT_LLM_MODELS = "groq/qwen/qwen3.8-27b,groq/openai/gpt-oss-20b,groq/openai/gpt-oss-120b"


@dataclass(frozen=True)
class Settings:
    llm_models: tuple[str, ...]
    llm_api_base: str | None
    llm_timeout_s: float
    database_url: str
    horizon_h: int
    demo_start_h: int | None
    sim_dir: Path = ROOT / "data" / "sim"
    model_dir: Path = ROOT / "models"
    cors_origins: tuple[str, ...] = ("http://localhost:3000", "http://127.0.0.1:3000")


@lru_cache
def get_settings() -> Settings:
    demo = os.getenv("DEMO_START_H")
    return Settings(
        llm_models=tuple(m.strip() for m in os.getenv("LLM_MODELS", DEFAULT_LLM_MODELS).split(",") if m.strip()),
        llm_api_base=os.getenv("LLM_API_BASE") or None,
        llm_timeout_s=float(os.getenv("LLM_TIMEOUT_S", "8")),
        database_url=os.getenv("DATABASE_URL", f"sqlite:///{ROOT / 'backend' / 'forgepulse.db'}"),
        horizon_h=int(os.getenv("RISK_HORIZON_H", "8")),
        demo_start_h=int(demo) if demo else None,
    )
