"""Risk motoru: MES/SAP adapter'larından özellik üretir, LightGBM ile skorlar, TreeSHAP ile açıklar.

SHAP değerleri LightGBM'in yerleşik TreeSHAP'ı (`pred_contrib=True`) ile hesaplanır: `shap`
kütüphanesinin TreeExplainer'ıyla aynı değerler, ek bağımlılık ve GPU olmadan.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

from backend.adapters.base import MESAdapter, SAPAdapter
from ml.features import FEATURE_BY_NAME, FEATURE_NAMES, build_features

# Risk skoru (0–100) bir indekstir: model olasılığı, uyarı eşiği her zaman 50'ye denk gelecek şekilde
# tek yönlü eşlenir. Eşik tesis/makine bazında değişse de sahadaki kullanıcı için "50 = uyarı" sabit kalır.
BANDS = (  # (alt sınır, anahtar, etiket, ikon)
    (75, "kritik", "KRİTİK", "i-lucide-octagon-alert"),
    (50, "yuksek", "YÜKSEK", "i-lucide-triangle-alert"),
    (30, "izle", "İZLE", "i-lucide-eye"),
    (0, "normal", "NORMAL", "i-lucide-circle-check"),
)

GROUP_ACTIONS: dict[str, tuple[str, str, str]] = {  # (önerilen iş, tahmini süre, SAP kısa metni ≤40 kr.)
    "titresim": ("Rulman ve mil yataklarını kontrol et, titreşim ölçümü yap", "~30 dk", "Titreşim artışı - rulman kontrolü"),
    "sicaklik": ("Soğutma devresini, fanı ve eşanjörü kontrol et", "~25 dk", "Sıcaklık artışı - soğutma kontrolü"),
    "cevrim": ("Kesici takımı / kalıbı kontrol et, gerekiyorsa değiştir", "~20 dk", "Çevrim kayması - takım kontrolü"),
    "mikro": ("Besleyiciyi ve yaklaşım sensörlerini temizle, ayarla", "~20 dk", "Mikro duruş artışı - besleme/sensör"),
    "bakim": ("Geciken periyodik bakımı öne çek (yağlama, filtre, kayış)", "~60 dk", "Geciken periyodik bakım - öne çek"),
    "akim": ("Motor yükünü ve yağlamayı kontrol et", "~20 dk", "Motor akımı artışı - yük kontrolü"),
    "gecmis": ("Son duruşun kök nedenini doğrula, tekrarlayan arızayı kontrol et", "~20 dk", "Tekrarlayan duruş - kök neden"),
    "baglam": ("Makineyi vardiya başında gözle kontrol et", "~10 dk", "Vardiya başı gözle kontrol"),
}

GROUP_KEYWORDS: dict[str, str] = {
    "titresim": r"rulman|titreşim|mil",
    "sicaklik": r"soğutma|sıcaklık|fan|ısınma",
    "cevrim": r"takım|çevrim|kalıp|ölçü",
    "mikro": r"sensör|besle|sıkış|pnömatik",
    "bakim": r"bakım|yağlama|filtre",
    "akim": r"bakım|yağlama|motor",
    "gecmis": r".",
    "baglam": r".",
}


def band_for(score: int) -> dict:
    for lo, key, label, icon in BANDS:
        if score >= lo:
            return {"key": key, "label": label, "icon": icon}
    raise AssertionError


def _fmt(x: float, nd: int = 1) -> str:
    return f"{x:.{nd}f}".replace(".", ",")


def describe(name: str, v: float, interval_h: float) -> tuple[str, str]:
    """(şu anki değer, normal) metinleri: sahadaki kullanıcının okuyacağı dille."""
    if pd.isna(v):
        return "ölçüm yok", "—"
    match name:
        case "cycle_ratio_24h" | "output_ratio_24h":
            return f"%{_fmt((v - 1) * 100, 0)} " + ("üstünde" if v >= 1 else "altında"), "plan ±%2"
        case "cycle_trend_6h":
            return f"+%{_fmt(v)}" if v >= 0 else f"−%{_fmt(-v)}", "±%1"
        case "micro_stops_24h":
            return f"{v:.0f} adet", "~25 adet"
        case "micro_trend_6h":
            return f"saatte +{_fmt(v)}" if v >= 0 else f"saatte {_fmt(v)}", "±0,5"
        case "vib_dev_24h" | "vib_trend_6h":
            return f"+{_fmt(v, 2)} mm/s" if v >= 0 else f"{_fmt(v, 2)} mm/s", "±0,1 mm/s"
        case "temp_dev_24h" | "temp_trend_6h":
            return f"+{_fmt(v)} °C" if v >= 0 else f"{_fmt(v)} °C", "±1 °C"
        case "current_dev_24h":
            return f"%{_fmt(v)}" if v < 0 else f"+%{_fmt(v)}", "±%2"
        case "hours_since_pm":
            return f"{v / 24:.0f} gün", f"{interval_h / 24:.0f} günde bir"
        case "pm_overdue_h":
            return (f"{v / 24:.0f} gün gecikmeli" if v > 0 else "zamanında"), "0 gün"
        case "downtime_count_30d":
            return f"{v:.0f} duruş", "≤1"
        case "hours_since_downtime":
            return f"{v / 24:.0f} gün önce", "—"
        case "shift":
            return ("gece", "gündüz", "akşam")[int(v)], "—"
    return _fmt(v), "—"


@dataclass
class Factor:
    feature: str
    group: str
    label: str
    value_text: str
    normal_text: str
    shap: float
    share: float  # riski yükselten toplam katkı içindeki pay (0–1)


class RiskEngine:
    def __init__(self, mes: MESAdapter, sap: SAPAdapter, model_dir: Path, feature_cache: Path | None = None):
        self.mes, self.sap = mes, sap
        self.booster = lgb.Booster(model_file=str(model_dir / "model.txt"))
        self.report = json.loads((model_dir / "report.json").read_text())
        self.threshold = float(self.report["threshold"])
        self.machines = mes.machines().set_index("machine_id")
        self.events = mes.downtime_events()
        self.hourly = mes.hourly().set_index(["machine_id", "h"]).sort_index()
        self.start_ts = pd.Timestamp(mes.hourly()["ts"].min())

        if feature_cache is not None and feature_cache.exists():
            feat = pd.read_parquet(feature_cache)
        else:
            feat = build_features(mes.hourly(), mes.machines(), mes.downtime_events(), sap.pm_orders())
        feat = feat[["machine_id", "h", "ts", "in_downtime", *FEATURE_NAMES]]
        feat["p"] = self.booster.predict(feat[FEATURE_NAMES])
        feat["score"] = self.to_score(feat["p"].to_numpy())
        self.feat = feat.set_index(["machine_id", "h"]).sort_index()
        self.max_h = int(feat["h"].max())

    # ── Skor ────────────────────────────────────────────────
    def to_score(self, p: np.ndarray) -> np.ndarray:
        t = self.threshold
        xs = [0.0, t * 0.5, t, 3 * t, 6 * t, 1.0]
        ys = [0.0, 30.0, 50.0, 75.0, 90.0, 100.0]
        return np.rint(np.interp(p, xs, ys)).astype(int)

    def ts(self, h: int) -> pd.Timestamp:
        return self.start_ts + pd.Timedelta(hours=h)

    def status(self, machine_id: str, h: int) -> str:
        row = self.hourly.loc[(machine_id, h)]
        if row["unplanned_stop_min"] > 0:
            return "plansiz_durus"
        if row["planned_stop_min"] > 0:
            return "planli_bakim"
        return "calisiyor"

    # ── Filo ────────────────────────────────────────────────
    def fleet(self, h: int) -> pd.DataFrame:
        now = self.feat.xs(h, level="h")
        prev = self.feat.xs(max(h - 4, 0), level="h")["score"]
        out = now[["score", "p", "in_downtime"]].copy()
        out["delta_4h"] = out["score"] - prev
        return out.join(self.machines).sort_values("score", ascending=False)

    # ── Açıklama ────────────────────────────────────────────
    def factors(self, machine_id: str, h: int, k: int = 3) -> list[Factor]:
        row = self.feat.loc[[(machine_id, h)], FEATURE_NAMES]
        contrib = self.booster.predict(row, pred_contrib=True)[0, :-1]
        pos_total = float(contrib[contrib > 0].sum()) or 1.0
        interval_h = float(self.machines.loc[machine_id, "pm_interval_days"]) * 24
        out = []
        for i in np.argsort(-contrib)[:k]:
            if contrib[i] <= 0:
                break
            name = FEATURE_NAMES[i]
            f = FEATURE_BY_NAME[name]
            value_text, normal_text = describe(name, float(row.iloc[0, i]), interval_h)
            out.append(Factor(name, f.group, f.label, value_text, normal_text, float(contrib[i]), float(contrib[i] / pos_total)))
        return out

    def recommended_action(self, factors: list[Factor]) -> dict:
        return self.recommended_action_for_group(factors[0].group if factors else "baglam")

    @staticmethod
    def recommended_action_for_group(group: str) -> dict:
        task, duration, sap_short = GROUP_ACTIONS[group]
        return {"group": group, "task": task, "duration": duration, "sap_short": sap_short}

    def similar_notifications(self, machine_id: str, h: int, group: str, k: int = 2) -> list[dict]:
        """Aynı makine tipinde, bu nedene benzeyen geçmiş SAP bildirimleri (metin araması)."""
        n = self.sap.notifications()
        type_key = self.machines.loc[machine_id, "type_key"]
        same_type = self.machines.index[self.machines["type_key"] == type_key]
        n = n[n["machine_id"].isin(same_type) & (n["created_ts"] < self.ts(h))]
        n = n[n["short_text"].str.contains(GROUP_KEYWORDS[group], flags=re.IGNORECASE, regex=True)
              | n["long_text"].str.contains(GROUP_KEYWORDS[group], flags=re.IGNORECASE, regex=True)]
        n = n.sort_values("created_ts", ascending=False).head(k)
        return [{"notif_no": r.notif_no, "date": r.created_ts.strftime("%d.%m.%Y"),
                 "short_text": r.short_text.split(": ", 1)[-1], "downtime_min": int(r.downtime_min),
                 "same_machine": r.machine_id == machine_id} for r in n.itertuples()]

    def trend(self, machine_id: str, h: int, hours: int = 48) -> list[dict]:
        s = self.feat.loc[machine_id].loc[max(0, h - hours + 1): h]
        ev = self.events[(self.events["machine_id"] == machine_id)]
        stops = set(ev["start_h"])
        return [{"h": int(i), "ts": self.ts(int(i)).isoformat(), "score": int(r.score), "stop": int(i) in stops}
                for i, r in s.iterrows()]

    def pick_demo_hour(self) -> int:
        """Demo anı: test döneminde aynı anda birden çok makinenin uyarıda olduğu, farklı nedenler taşıyan bir saat."""
        test_start = int((pd.Timestamp(self.report["split"]["test_start"]) - self.start_ts) / pd.Timedelta(hours=1))
        f = self.feat.reset_index()
        f = f[(f["h"] >= test_start + 24) & (f["h"] <= self.max_h - 48) & (f["h"] % 24 == 6)]  # vardiya başı 06:00
        alerts = f[f["score"] >= 50].groupby("h").agg(n=("score", "size"), top=("score", "max"))
        alerts = alerts[(alerts["n"] >= 3) & (alerts["n"] <= 6)]
        return int(alerts.sort_values(["n", "top"], ascending=False).index[0]) if len(alerts) else test_start + 24 * 14 + 6
