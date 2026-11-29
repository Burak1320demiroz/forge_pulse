"""LightGBM duruş modeli: zaman sıralı eğitim, eşik seçimi, geçmişe dönük test ve baz çizgisi.

Bölme (sızıntı olmaması için zamana göre):
  eğitim     2025-12-01 → 2026-07-31
  doğrulama  2026-08-01 → 2026-09-30   (erken durdurma + uyarı eşiği)
  test       2026-10-01 → 2026-11-30   (geçmişe dönük test; raporlanan rakamlar)

Çalıştırma:  uv run python -m ml.train
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

from ml.evaluate import event_metrics, shap_cause_accuracy
from ml.features import FEATURE_BY_NAME, FEATURE_NAMES, HORIZON_H, add_labels, build_features

ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / "data" / "sim"
MODELS = ROOT / "models"

VAL_START = pd.Timestamp("2026-08-01")
TEST_START = pd.Timestamp("2026-10-01")
WARMUP_H = 7 * 24
MAX_FA_PER_MACHINE_WEEK = 0.6  # KPI hedefi ≤ 1; doğrulamada daha sıkı tutup pay bırakıyoruz

PARAMS = dict(
    objective="binary", learning_rate=0.03, num_leaves=31, min_data_in_leaf=80,
    feature_fraction=0.85, bagging_fraction=0.8, bagging_freq=1, lambda_l2=5.0,
    verbose=-1, seed=7, num_threads=0,
)


def load_sim() -> dict[str, pd.DataFrame]:
    return {n: pd.read_parquet(SIM / f"{n}.parquet") for n in
            ("machines", "mes_hourly", "downtime_events", "sap_notifications", "pm_orders")}


def make_dataset(sim: dict[str, pd.DataFrame]) -> pd.DataFrame:
    feat = build_features(sim["mes_hourly"], sim["machines"], sim["downtime_events"], sim["pm_orders"])
    feat = add_labels(feat, sim["downtime_events"])
    feat.to_parquet(SIM / "features.parquet", index=False)
    return feat


BASELINE_COLS = ["vib_dev_24h", "temp_dev_24h", "micro_stops_24h", "cycle_ratio_24h", "current_dev_24h"]


def baseline_alert(df: pd.DataFrame, ref: pd.DataFrame, q: float) -> np.ndarray:
    """Klasik eşik alarmı: herhangi bir 24 sa hareketli ortalama, normal dönemin q persentilini aşarsa."""
    normal = ref[ref["y"] == 0]
    alert = np.zeros(len(df), dtype=bool)
    for c in BASELINE_COLS:
        alert |= (df[c] > normal[c].quantile(q)).to_numpy()
    return alert


def pick_baseline_q(va: pd.DataFrame, tr: pd.DataFrame, events: pd.DataFrame) -> float:
    """Baz çizgisine de modelle aynı yanlış alarm bütçesi verilir (adil kıyas)."""
    best_q, best_cap = 0.999, -1.0
    for q in (0.95, 0.97, 0.98, 0.985, 0.99, 0.993, 0.995, 0.997, 0.999):
        m = event_metrics(va, baseline_alert(va, tr, q), events)
        if m["false_alarm_per_machine_week"] <= MAX_FA_PER_MACHINE_WEEK and m["capture_rate"] > best_cap:
            best_q, best_cap = q, m["capture_rate"]
    return best_q


def pick_threshold(val: pd.DataFrame, events: pd.DataFrame) -> tuple[float, list[dict]]:
    curve = []
    for thr in np.round(np.arange(0.05, 0.96, 0.025), 3):
        m = event_metrics(val, (val["score"] >= thr).to_numpy(), events)
        curve.append({"threshold": float(thr), "capture": m["capture_rate"],
                      "fa_per_machine_week": m["false_alarm_per_machine_week"]})
    ok = [c for c in curve if c["fa_per_machine_week"] <= MAX_FA_PER_MACHINE_WEEK]
    best = max(ok, key=lambda c: (c["capture"], c["threshold"])) if ok else curve[-1]
    return best["threshold"], curve


def tradeoff_curves(te: pd.DataFrame, tr: pd.DataFrame, events: pd.DataFrame) -> dict:
    """Test döneminde yakalama ↔ yanlış alarm eğrileri: iki yöntemi eşit yanlış alarm düzeyinde kıyaslamak için."""
    model = []
    for thr in np.round(np.arange(0.03, 0.6, 0.01), 3):
        m = event_metrics(te, (te["score"] >= thr).to_numpy(), events)
        model.append({"threshold": float(thr), "capture": m["capture_rate"], "fa": m["false_alarm_per_machine_week"]})
    base = []
    for q in (0.9, 0.93, 0.95, 0.97, 0.98, 0.985, 0.99, 0.993, 0.995, 0.997, 0.999):
        m = event_metrics(te, baseline_alert(te, tr, q), events)
        base.append({"quantile": q, "capture": m["capture_rate"], "fa": m["false_alarm_per_machine_week"]})

    def at(curve: list[dict], fa: float) -> float:
        ok = [c["capture"] for c in curve if c["fa"] <= fa]
        return max(ok) if ok else 0.0

    return {"model": model, "baseline": base,
            "capture_at_fa": {str(fa): {"model": at(model, fa), "baseline": at(base, fa)} for fa in (0.25, 0.5, 1.0)}}


def strip(m: dict) -> dict:
    return {k: v for k, v in m.items() if not k.startswith("_")}


def main() -> None:
    sim = load_sim()
    print("Özellikler üretiliyor…")
    data = make_dataset(sim)
    ok = (~data["in_downtime"]) & (data["h"] >= WARMUP_H)
    data = data[ok].reset_index(drop=True)

    tr = data[data["ts"] < VAL_START]
    va = data[(data["ts"] >= VAL_START) & (data["ts"] < TEST_START)].copy()
    te = data[data["ts"] >= TEST_START].copy()
    ev = sim["downtime_events"]
    ev_va = ev[(ev["start_ts"] >= VAL_START) & (ev["start_ts"] < TEST_START)]
    ev_te = ev[ev["start_ts"] >= TEST_START]
    print(f"Satır: eğitim {len(tr):,} · doğrulama {len(va):,} · test {len(te):,} · pozitif oranı {tr['y'].mean():.2%}")

    dtr = lgb.Dataset(tr[FEATURE_NAMES], tr["y"], categorical_feature=["shift"])
    dva = lgb.Dataset(va[FEATURE_NAMES], va["y"], reference=dtr)
    booster = lgb.train(PARAMS, dtr, num_boost_round=2000, valid_sets=[dva],
                        callbacks=[lgb.early_stopping(100, verbose=False)])

    va["score"] = booster.predict(va[FEATURE_NAMES], num_iteration=booster.best_iteration)
    te["score"] = booster.predict(te[FEATURE_NAMES], num_iteration=booster.best_iteration)
    thr, curve = pick_threshold(va, ev_va)

    m_te = event_metrics(te, (te["score"] >= thr).to_numpy(), ev_te)
    base_q = pick_baseline_q(va, tr, ev_va)
    base_te = event_metrics(te, baseline_alert(te, tr, base_q), ev_te)
    contrib = booster.predict(te[FEATURE_NAMES], num_iteration=booster.best_iteration, pred_contrib=True)[:, :-1]
    shap_acc = shap_cause_accuracy(m_te["_events"], te, contrib, FEATURE_NAMES)
    imp = np.abs(contrib).mean(axis=0)
    global_imp = sorted(({"feature": n, "label": FEATURE_BY_NAME[n].label, "mean_abs_shap": float(v)}
                         for n, v in zip(FEATURE_NAMES, imp)), key=lambda d: -d["mean_abs_shap"])

    report = {
        "trained_at": datetime.now().isoformat(timespec="seconds"),
        "data": "SENTETİK · 20 makine × 12 ay saatlik simülasyon",
        "horizon_h": HORIZON_H,
        "split": {"train_end": str(VAL_START.date()), "test_start": str(TEST_START.date())},
        "best_iteration": booster.best_iteration,
        "threshold": thr,
        "row_metrics_test": {
            "roc_auc": float(roc_auc_score(te["y"], te["score"])),
            "pr_auc": float(average_precision_score(te["y"], te["score"])),
            "positive_rate": float(te["y"].mean()),
        },
        "model_test": strip(m_te),
        "baseline_test": strip(base_te) | {"quantile": base_q},
        "shap_cause": shap_acc,
        "global_importance": global_imp,
        "threshold_curve_val": curve,
        "tradeoff_test": tradeoff_curves(te, tr, ev_te),
    }
    MODELS.mkdir(exist_ok=True)
    booster.save_model(str(MODELS / "model.txt"), num_iteration=booster.best_iteration)
    (MODELS / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))

    r = report
    print(f"\nEşik: {thr:.3f}   ROC-AUC {r['row_metrics_test']['roc_auc']:.3f}   PR-AUC {r['row_metrics_test']['pr_auc']:.3f}")
    for name, mm in (("Model", r["model_test"]), ("Baz çizgisi", r["baseline_test"])):
        print(f"{name:12s} yakalama {mm['capture_rate']:.0%} (öngörülebilir {mm['capture_rate_predictable']:.0%})"
              f" · yanlış alarm {mm['false_alarm_per_machine_week']:.2f}/makine-hafta"
              f" · uyarı isabeti {mm['alert_precision']:.0%} · medyan öncül {mm['median_lead_h']} sa")
    print("Eşit yanlış alarmda yakalama (model / baz):",
          {k: f"{v['model']:.0%} / {v['baseline']:.0%}" for k, v in r["tradeoff_test"]["capture_at_fa"].items()})
    print("Nedene göre yakalama:", {k: f"{v:.0%}" for k, v in r["model_test"]["capture_by_cause"].items()})
    print(f"SHAP doğru neden: ilk 3'te {shap_acc['top3_correct_rate']:.0%} · 1. sırada {shap_acc['top1_correct_rate']:.0%} (n={shap_acc['n']})",
          {k: f"{v:.0%}" for k, v in shap_acc["by_cause"].items()})
    print("En etkili özellikler:", [g["feature"] for g in global_imp[:6]])


if __name__ == "__main__":
    main()
