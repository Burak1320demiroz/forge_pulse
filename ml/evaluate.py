"""Olay bazlı değerlendirme: sahada önemli olan satır doğruluğu değil, duruşun önceden yakalanması.

- Yakalama: duruştan önceki 8 saatin herhangi birinde (en geç 1 saat önce) uyarı varsa yakalandı.
- Yanlış alarm: ardışık uyarı saatleri tek bir uyarı sayılır; ardından 8 saat içinde duruş yoksa yanlış.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from ml.features import CAUSE_GROUPS, FEATURE_BY_NAME, HORIZON_H


def alert_episodes(scored: pd.DataFrame, alert: np.ndarray) -> pd.DataFrame:
    """Ardışık uyarı saatlerini epizotlara birleştirir."""
    s = scored.loc[alert, ["machine_id", "h"]].sort_values(["machine_id", "h"])
    if s.empty:
        return pd.DataFrame(columns=["machine_id", "start_h", "end_h"])
    new = (s["machine_id"] != s["machine_id"].shift()) | (s["h"] != s["h"].shift() + 1)
    s["ep"] = new.cumsum()
    return s.groupby("ep").agg(machine_id=("machine_id", "first"), start_h=("h", "min"), end_h=("h", "max")).reset_index(drop=True)


def event_metrics(scored: pd.DataFrame, alert: np.ndarray, events: pd.DataFrame, horizon_h: int = HORIZON_H) -> dict:
    alert_set = set(zip(scored.loc[alert, "machine_id"], scored.loc[alert, "h"]))
    captured, leads = [], []
    for ev in events.itertuples():
        hrs = [ev.start_h - d for d in range(1, horizon_h + 1) if (ev.machine_id, ev.start_h - d) in alert_set]
        captured.append(bool(hrs))
        leads.append(ev.start_h - min(hrs) if hrs else np.nan)
    ev = events.assign(captured=captured, lead_h=leads)

    eps = alert_episodes(scored, alert)
    starts_by_m = {m: np.sort(g["start_h"].to_numpy()) for m, g in events.groupby("machine_id")}
    false = []
    for e in eps.itertuples():
        st = starts_by_m.get(e.machine_id, np.array([]))
        false.append(not np.any((st > e.start_h) & (st <= e.end_h + horizon_h)))
    eps = eps.assign(false=false)

    n_machines = scored["machine_id"].nunique()
    weeks = (scored["h"].max() - scored["h"].min() + 1) / (24 * 7)
    predictable = ev[ev["cause"] != "ani_ariza"]
    return {
        "events": int(len(ev)),
        "capture_rate": float(ev["captured"].mean()) if len(ev) else 0.0,
        "capture_rate_predictable": float(predictable["captured"].mean()) if len(predictable) else 0.0,
        "median_lead_h": float(np.nanmedian(ev["lead_h"])) if ev["captured"].any() else None,
        "alerts": int(len(eps)),
        "false_alarms": int(eps["false"].sum()) if len(eps) else 0,
        "false_alarm_per_machine_week": float(eps["false"].sum() / (n_machines * weeks)) if len(eps) else 0.0,
        "alert_precision": float(1 - eps["false"].mean()) if len(eps) else 0.0,
        "capture_by_cause": {k: float(v) for k, v in ev.groupby("cause")["captured"].mean().items()},
        "_events": ev,
    }


def top_factors(contrib_row: np.ndarray, names: list[str], k: int = 3) -> list[tuple[str, float]]:
    """Riski en çok YÜKSELTEN k faktör (pozitif SHAP katkısı)."""
    order = np.argsort(-contrib_row)
    return [(names[i], float(contrib_row[i])) for i in order[:k] if contrib_row[i] > 0]


def shap_cause_accuracy(ev: pd.DataFrame, scored: pd.DataFrame, contrib: np.ndarray, names: list[str]) -> dict:
    """Yakalanan ve nedeni bilinen duruşlarda SHAP'ın ilk 3 faktörü doğru neden grubunu içeriyor mu?

    Ölçüm, duruştan önceki pencerede riskin en yüksek olduğu saatte yapılır (uyarı kartının gösterdiği an).
    """
    pos = {(m, h): i for i, (m, h) in enumerate(zip(scored["machine_id"], scored["h"]))}
    hits, hits1, per_cause = [], [], {}
    for e in ev[ev["captured"] & ev["cause"].isin(CAUSE_GROUPS)].itertuples():
        rows = [pos[(e.machine_id, e.start_h - d)] for d in range(1, HORIZON_H + 1) if (e.machine_id, e.start_h - d) in pos]
        if not rows:
            continue
        best = max(rows, key=lambda i: scored["score"].iat[i])
        top = top_factors(contrib[best], names)
        groups = {FEATURE_BY_NAME[n].group for n, _ in top}
        ok = bool(groups & CAUSE_GROUPS[e.cause])
        hits.append(ok)
        hits1.append(bool(top) and FEATURE_BY_NAME[top[0][0]].group in CAUSE_GROUPS[e.cause])
        per_cause.setdefault(e.cause, []).append(ok)
    return {
        "n": len(hits),
        "top3_correct_rate": float(np.mean(hits)) if hits else 0.0,
        "top1_correct_rate": float(np.mean(hits1)) if hits1 else 0.0,
        "by_cause": {k: float(np.mean(v)) for k, v in per_cause.items()},
    }
