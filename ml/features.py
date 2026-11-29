"""Özellik üretimi: her makine-saat için son 24 saatlik pencereden.

Hem eğitim (ml/train.py) hem servis (backend) aynı fonksiyonu kullanır; eğitim/servis
farkı oluşmaz. Tüm sensör özellikleri makine tipinin normaline göre görecelidir, böylece
model farklı makine tiplerinde aynı dili konuşur.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

HORIZON_H = 8


@dataclass(frozen=True)
class Feature:
    name: str
    group: str  # SHAP "doğru neden" değerlendirmesi ve UI gruplaması
    label: str  # sahadaki kullanıcının okuyacağı Türkçe ad
    unit: str = ""


FEATURES: tuple[Feature, ...] = (
    Feature("cycle_ratio_24h", "cevrim", "Çevrim süresi (24 sa ort., normale göre)", "×"),
    Feature("cycle_trend_6h", "cevrim", "Çevrim süresi artışı (son 6 sa)", "%"),
    Feature("output_ratio_24h", "cevrim", "Üretim adedi (24 sa, plana göre)", "×"),
    Feature("micro_stops_24h", "mikro", "Mikro duruş sayısı (24 sa)", "adet"),
    Feature("micro_trend_6h", "mikro", "Mikro duruş artışı (son 6 sa, saatlik)", "adet/sa"),
    Feature("vib_dev_24h", "titresim", "Titreşim (24 sa ort., normale göre)", "mm/s"),
    Feature("vib_trend_6h", "titresim", "Titreşim artışı (son 6 sa)", "mm/s"),
    Feature("temp_dev_24h", "sicaklik", "Sıcaklık (24 sa ort., normale göre)", "°C"),
    Feature("temp_trend_6h", "sicaklik", "Sıcaklık artışı (son 6 sa)", "°C"),
    Feature("current_dev_24h", "akim", "Motor akımı (24 sa, normale göre)", "%"),
    Feature("hours_since_pm", "bakim", "Son planlı bakımdan beri geçen süre", "sa"),
    Feature("pm_overdue_h", "bakim", "Planlı bakım gecikmesi", "sa"),
    Feature("downtime_count_30d", "gecmis", "Son 30 günde plansız duruş", "adet"),
    Feature("hours_since_downtime", "gecmis", "Son plansız duruştan beri", "sa"),
    Feature("shift", "baglam", "Vardiya", ""),
)
FEATURE_NAMES = [f.name for f in FEATURES]
FEATURE_BY_NAME = {f.name: f for f in FEATURES}

# Bozulma nedeni → SHAP'ın bulması beklenen özellik grupları
CAUSE_GROUPS: dict[str, set[str]] = {
    "rulman_asinmasi": {"titresim"},
    "cevrim_kaymasi": {"cevrim"},
    "mikro_durus": {"mikro"},
    "asiri_isinma": {"sicaklik"},
    "bakim_gecikmesi": {"bakim", "akim"},
}


def _roll(g: pd.core.groupby.SeriesGroupBy, w: int, fn: str = "mean") -> pd.Series:
    return getattr(g.rolling(w, min_periods=max(1, w // 3)), fn)().reset_index(level=0, drop=True)


def build_features(
    hourly: pd.DataFrame,
    machines: pd.DataFrame,
    events: pd.DataFrame,
    pm_orders: pd.DataFrame,
) -> pd.DataFrame:
    """Saatlik MES verisinden makine-saat özellik tablosu üretir (yalnızca geçmişe bakar)."""
    df = hourly.sort_values(["machine_id", "h"]).reset_index(drop=True).copy()
    m = machines.set_index("machine_id")
    base = df["machine_id"].map

    # Normale göre sapmalar (makine tipine/makineye özgü baz)
    df["_cyc_rel"] = df["cycle_time_s"] / base(m["planned_cycle_s"])
    load = (df["run_min"] / 60).clip(0, 1)
    df["_vib_dev"] = np.where(load > 0.2, df["vibration_mm_s"] - base(m["vib_base_mm_s"]) * (0.6 + 0.4 * load), np.nan)
    df["_temp_dev"] = np.where(load > 0.2, df["temp_c"] - base(m["temp_base_c"]) + 8 * (1 - load), np.nan)
    df["_cur_dev"] = np.where(load > 0.2, df["current_a"] / (base(m["current_base_a"]) * load) - 1, np.nan)
    planned_parts = df["run_min"] * 60 / base(m["planned_cycle_s"])
    df["_out_rel"] = np.where(planned_parts > 0, df["parts"] / planned_parts, np.nan)
    df["_micro_rate"] = np.where(df["run_min"] > 0, df["micro_stops"] / (df["run_min"] / 60), np.nan)

    g = df.groupby("machine_id")
    out = df[["machine_id", "h", "ts"]].copy()
    out["cycle_ratio_24h"] = _roll(g["_cyc_rel"], 24)
    out["cycle_trend_6h"] = (_roll(g["_cyc_rel"], 6) / _roll(g["_cyc_rel"], 168) - 1) * 100
    out["output_ratio_24h"] = _roll(g["_out_rel"], 24)
    out["micro_stops_24h"] = _roll(g["micro_stops"], 24, "sum")
    out["micro_trend_6h"] = _roll(g["_micro_rate"], 6) - _roll(g["_micro_rate"], 168)
    out["vib_dev_24h"] = _roll(g["_vib_dev"], 24)
    out["vib_trend_6h"] = _roll(g["_vib_dev"], 6) - _roll(g["_vib_dev"], 168)
    out["temp_dev_24h"] = _roll(g["_temp_dev"], 24)
    out["temp_trend_6h"] = _roll(g["_temp_dev"], 6) - _roll(g["_temp_dev"], 168)
    out["current_dev_24h"] = _roll(g["_cur_dev"], 24) * 100
    out["shift"] = (df["h"] % 24 // 8).astype(int)  # 0: gece, 1: gündüz, 2: akşam

    # SAP PM: son planlı bakım ve gecikme
    out["hours_since_pm"] = np.nan
    out["pm_overdue_h"] = 0.0
    out["downtime_count_30d"] = 0.0
    out["hours_since_downtime"] = np.nan
    for mid, idx in out.groupby("machine_id").groups.items():
        hs = out.loc[idx, "h"].to_numpy()
        interval = float(m.loc[mid, "pm_interval_days"]) * 24
        pms = np.sort(pm_orders.loc[pm_orders["machine_id"] == mid, "actual_h"].to_numpy())
        k = np.searchsorted(pms, hs, side="right") - 1
        last = np.where(k >= 0, pms[np.clip(k, 0, None)], np.nan)
        since = hs - last
        out.loc[idx, "hours_since_pm"] = since
        out.loc[idx, "pm_overdue_h"] = np.clip(since - interval, 0, None)

        starts = np.sort(events.loc[events["machine_id"] == mid, "start_h"].to_numpy())
        # yalnızca t anında bilinen (başlamış) duruşlar
        n_before = np.searchsorted(starts, hs, side="right")
        n_before_30 = np.searchsorted(starts, hs - 30 * 24, side="right")
        out.loc[idx, "downtime_count_30d"] = n_before - n_before_30
        last_dt = np.where(n_before > 0, starts[np.clip(n_before - 1, 0, None)], np.nan)
        out.loc[idx, "hours_since_downtime"] = np.minimum(hs - last_dt, 24 * 90)

    out["in_downtime"] = (df["unplanned_stop_min"] > 0) | (df["planned_stop_min"] > 0)
    return out


def add_labels(feat: pd.DataFrame, events: pd.DataFrame, horizon_h: int = HORIZON_H) -> pd.DataFrame:
    """y = 1 ⇔ bu makinede (t, t+horizon] aralığında plansız duruş başlıyor."""
    feat = feat.copy()
    feat["y"] = 0
    feat["target_event"] = None
    feat["target_cause"] = None
    key = feat.set_index(["machine_id", "h"]).index
    pos = {}
    for ev in events.itertuples():
        for d in range(1, horizon_h + 1):
            pos[(ev.machine_id, ev.start_h - d)] = (ev.event_id, ev.cause)
    hit = np.array([k in pos for k in key])
    feat.loc[hit, "y"] = 1
    vals = [pos[k] for k in key[hit]]
    feat.loc[hit, "target_event"] = [v[0] for v in vals]
    feat.loc[hit, "target_cause"] = [v[1] for v in vals]
    return feat
