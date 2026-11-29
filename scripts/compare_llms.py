"""Üç Groq modelini demo uyarılarında kıyaslar (sunum Slayt 8 için).

Ölçülenler: gecikme, çıktı uzunluğu (≤45 kelime kuralı) ve sayı sadakati
(çıktıdaki her sayı girdide var mı? → uydurma rakam yok).
Çalıştırma: uv run python -m scripts.compare_llms
"""

from __future__ import annotations

import json
import re
import statistics
import time
from pathlib import Path

import litellm

from backend.adapters.sim import MockSAP, SimMES
from backend.config import get_settings
from backend.services.narrate import SYSTEM_PROMPT, FactorItem, FactorSummary, _reasoning_args, _user_prompt, model_label
from backend.services.risk import RiskEngine

DEMO = [("M15", 7860), ("M09", 7860), ("M02", 7860), ("M19", 7989), ("M06", 8196)]
RUNS = 3
NUM = re.compile(r"\d+(?:[.,]\d+)?")


def summaries(e: RiskEngine) -> list[FactorSummary]:
    out = []
    for mid, h in DEMO:
        f = e.factors(mid, h)
        a = e.recommended_action(f)
        sim = e.similar_notifications(mid, h, a["group"])
        out.append(FactorSummary(
            makine_tipi=str(e.machines.loc[mid, "type_label"]), risk_skoru=int(e.feat.loc[(mid, h), "score"]), ufuk_saat=8,
            faktorler=[FactorItem(ad=x.label, deger=x.value_text, normal=x.normal_text) for x in f],
            onerilen_is=a["task"], benzer_gecmis_isler=[s["short_text"] for s in sim]))
    return out


def main() -> None:
    s = get_settings()
    e = RiskEngine(SimMES(s.sim_dir), MockSAP(s.sim_dir), s.model_dir, s.sim_dir / "features.parquet")
    cases = summaries(e)
    report = {"cases": len(cases), "runs": RUNS, "models": {}}
    for model in sorted(s.llm_models):  # sıralamadan bağımsız, sabit sırada ölç
        lat, words, faithful, ok, samples = [], [], [], 0, []
        for c in cases:
            prompt = _user_prompt(c)
            allowed = {n.replace(",", ".") for n in NUM.findall(prompt)}
            for _ in range(RUNS):
                t = time.perf_counter()
                try:
                    r = litellm.completion(model=model, messages=[{"role": "system", "content": SYSTEM_PROMPT},
                                                                  {"role": "user", "content": prompt}],
                                           temperature=0.2, max_tokens=600, timeout=20, **_reasoning_args(model))
                except Exception as ex:
                    print(model, "hata:", type(ex).__name__)
                    continue
                lat.append(time.perf_counter() - t)
                text = (r.choices[0].message.content or "").strip()
                ok += bool(text)
                words.append(len(text.split()))
                faithful.append(all(n.replace(",", ".") in allowed for n in NUM.findall(text)))
                if len(samples) < 2:
                    samples.append(text)
        label = model_label(model)
        report["models"][label] = {
            "id": model, "calls": len(lat), "non_empty": ok,
            "latency_median_s": round(statistics.median(lat), 2), "latency_p90_s": round(sorted(lat)[int(0.9 * (len(lat) - 1))], 2),
            "words_median": statistics.median(words), "within_45_words": round(sum(w <= 45 for w in words) / len(words), 2),
            "number_fidelity": round(sum(faithful) / len(faithful), 2), "samples": samples,
        }
        m = report["models"][label]
        print(f"{label:14s} medyan {m['latency_median_s']} sn · p90 {m['latency_p90_s']} sn · {m['words_median']} kelime"
              f" · ≤45 kelime {m['within_45_words']:.0%} · sayı sadakati {m['number_fidelity']:.0%} · {m['non_empty']}/{m['calls']} dolu")
    Path("reports").mkdir(exist_ok=True)
    Path("reports/llm_comparison.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
