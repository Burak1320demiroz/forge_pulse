#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (accuracy_score, precision_score, recall_score,
                             f1_score, roc_auc_score, roc_curve, confusion_matrix)
from xgboost import XGBClassifier
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
import joblib
import json
import os
from datetime import datetime

# ─────────────────────────── AYARLAR ───────────────────────────
DATA_DIR = "data"
CSV_PATH = os.path.join(DATA_DIR, "ai4i2020.csv")
MODEL_PATH = os.path.join(DATA_DIR, "best_model.pkl")
SCALER_PATH = os.path.join(DATA_DIR, "scaler.pkl")
INFO_PATH = os.path.join(DATA_DIR, "model_info.json")
CHART_PATH = os.path.join(DATA_DIR, "model_comparison.png")

FEATURE_COLS = [
    'Air temperature [K]', 'Process temperature [K]',
    'Rotational speed [rpm]', 'Torque [Nm]', 'Tool wear [min]'
]
TARGET_COL = 'Machine failure'
FAILURE_TYPES = ['TWF', 'HDF', 'PWF', 'OSF', 'RNF']

print("=" * 60)
print("  ForgePulse — Model Eğitim Başlatılıyor")
print("=" * 60)

# ─────────────────────────── 1. VERİ OKUMA ───────────────────────────
print("\n[1/8] CSV okunuyor...")
df = pd.read_csv(CSV_PATH)
print(f"   → {len(df)} satır, {len(df.columns)} sütun yüklendi")

# Type encode
type_map = {'L': 0, 'M': 1, 'H': 2}
df['Type_encoded'] = df['Type'].map(type_map)

# Feature ve target hazırla
all_feature_cols = FEATURE_COLS + ['Type_encoded']
X = df[all_feature_cols].copy()
y = df[TARGET_COL].copy()

# ─────────────────────────── 2. TRAIN/TEST SPLIT ───────────────────────────
print("[2/8] Train/Test ayrılıyor (%80/%20)...")
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)
print(f"   → Train: {len(X_train)}, Test: {len(X_test)}")

# StandardScaler — sadece train'e fit
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)

# ─────────────────────────── 3. MODEL EĞİTİMİ ───────────────────────────
print("[3/8] 3 model eğitiliyor...")
models = {
    'LogisticRegression': LogisticRegression(max_iter=1000, random_state=42),
    'RandomForest': RandomForestClassifier(n_estimators=100, random_state=42),
    'XGBoost': XGBClassifier(n_estimators=100, random_state=42, eval_metric='logloss')
}

results = {}
roc_data = {}

for name, model in models.items():
    model.fit(X_train_scaled, y_train)
    y_pred = model.predict(X_test_scaled)
    y_proba = model.predict_proba(X_test_scaled)[:, 1]

    acc = accuracy_score(y_test, y_pred)
    prec = precision_score(y_test, y_pred, zero_division=0)
    rec = recall_score(y_test, y_pred, zero_division=0)
    f1 = f1_score(y_test, y_pred, zero_division=0)
    auc = roc_auc_score(y_test, y_proba)
    fpr, tpr, _ = roc_curve(y_test, y_proba)
    cm = confusion_matrix(y_test, y_pred)

    results[name] = {
        'accuracy': round(acc, 4),
        'precision': round(prec, 4),
        'recall': round(rec, 4),
        'f1': round(f1, 4),
        'auc': round(auc, 4),
        'cm': cm,
        'fpr': fpr,
        'tpr': tpr,
        'model_obj': model
    }
    roc_data[name] = (fpr, tpr, auc)
    print(f"   ✓ {name}: AUC={auc:.4f}, F1={f1:.4f}")

# ─────────────────────────── 4. EN İYİ MODEL ───────────────────────────
print("[4/8] En iyi model seçiliyor...")
best_name = max(results, key=lambda k: results[k]['auc'])
best_model = results[best_name]['model_obj']
print(f"   → En iyi: {best_name} (AUC={results[best_name]['auc']:.4f})")

# Feature importances
feature_names = all_feature_cols
fi_rf = dict(zip(feature_names, models['RandomForest'].feature_importances_))
fi_xgb = dict(zip(feature_names, models['XGBoost'].feature_importances_))

# ─────────────────────────── 5. GRAFİK ───────────────────────────
print("[5/8] Grafik oluşturuluyor...")
fig, axes = plt.subplots(3, 2, figsize=(16, 14))
fig.patch.set_facecolor('#0a0e1a')
plt.subplots_adjust(hspace=0.35, wspace=0.3)

colors = {'LogisticRegression': '#00d4ff', 'RandomForest': '#10b981', 'XGBoost': '#f59e0b'}

# [0,0] ROC Eğrileri
ax = axes[0, 0]
ax.set_facecolor('#111827')
for name, (fpr, tpr, auc_val) in roc_data.items():
    ax.plot(fpr, tpr, color=colors[name], lw=2, label=f'{name} (AUC={auc_val:.3f})')
ax.plot([0, 1], [0, 1], 'w--', alpha=0.3)
ax.set_title('ROC Eğrileri', color='white', fontsize=12, fontweight='bold')
ax.set_xlabel('FPR', color='white')
ax.set_ylabel('TPR', color='white')
ax.legend(fontsize=8, facecolor='#1f2937', edgecolor='#1f2937', labelcolor='white')
ax.tick_params(colors='white')

# [0,1] Grouped Bar
ax = axes[0, 1]
ax.set_facecolor('#111827')
x_pos = np.arange(3)
metric_keys = ['accuracy', 'f1', 'auc']
width = 0.25
for i, name in enumerate(models.keys()):
    vals = [results[name][m] for m in metric_keys]
    ax.bar(x_pos + i * width, vals, width, label=name, color=colors[name], alpha=0.85)
ax.set_xticks(x_pos + width)
ax.set_xticklabels(['Accuracy', 'F1', 'AUC'], color='white')
ax.set_title('Model Karşılaştırma', color='white', fontsize=12, fontweight='bold')
ax.legend(fontsize=8, facecolor='#1f2937', edgecolor='#1f2937', labelcolor='white')
ax.tick_params(colors='white')
ax.set_ylim(0, 1.05)

# [1,0] RF Feature Importance
ax = axes[1, 0]
ax.set_facecolor('#111827')
sorted_rf = sorted(fi_rf.items(), key=lambda x: x[1], reverse=True)
ax.barh([s[0] for s in sorted_rf], [s[1] for s in sorted_rf], color='#10b981')
ax.set_title('Random Forest Feature Importance', color='white', fontsize=12, fontweight='bold')
ax.tick_params(colors='white')

# [1,1] XGB Feature Importance
ax = axes[1, 1]
ax.set_facecolor('#111827')
sorted_xgb = sorted(fi_xgb.items(), key=lambda x: x[1], reverse=True)
ax.barh([s[0] for s in sorted_xgb], [s[1] for s in sorted_xgb], color='#f59e0b')
ax.set_title('XGBoost Feature Importance', color='white', fontsize=12, fontweight='bold')
ax.tick_params(colors='white')

# [2,0] LR Confusion Matrix
ax = axes[2, 0]
sns.heatmap(results['LogisticRegression']['cm'], annot=True, fmt='d', cmap='Blues',
            ax=ax, cbar=False, xticklabels=['Normal', 'Arıza'], yticklabels=['Normal', 'Arıza'])
ax.set_title('Logistic Regression — Confusion Matrix', color='white', fontsize=12, fontweight='bold')
ax.set_xlabel('Tahmin', color='white')
ax.set_ylabel('Gerçek', color='white')
ax.tick_params(colors='white')

# [2,1] RF Confusion Matrix
ax = axes[2, 1]
sns.heatmap(results['RandomForest']['cm'], annot=True, fmt='d', cmap='Greens',
            ax=ax, cbar=False, xticklabels=['Normal', 'Arıza'], yticklabels=['Normal', 'Arıza'])
ax.set_title('Random Forest — Confusion Matrix', color='white', fontsize=12, fontweight='bold')
ax.set_xlabel('Tahmin', color='white')
ax.set_ylabel('Gerçek', color='white')
ax.tick_params(colors='white')

plt.savefig(CHART_PATH, dpi=150, bbox_inches='tight', facecolor='#0a0e1a')
plt.close()
print(f"   → Kaydedildi: {CHART_PATH}")

# ─────────────────────────── 6. VERİ ANALİZİ ───────────────────────────
print("[6/8] Veri analizi yapılıyor...")

# A) Optimal değerler (arızasız kayıtlar)
normal_df = df[df[TARGET_COL] == 0]
optimal_ranges = {}
for col in FEATURE_COLS:
    optimal_ranges[col] = {
        'mean': round(float(normal_df[col].mean()), 2),
        'std': round(float(normal_df[col].std()), 2),
        'min': round(float(normal_df[col].min()), 2),
        'max': round(float(normal_df[col].max()), 2),
        'median': round(float(normal_df[col].median()), 2)
    }

# B) Hızlı üretim parametreleri
rpm_median = df['Rotational speed [rpm]'].median()
fast_df = df[(df[TARGET_COL] == 0) & (df['Rotational speed [rpm]'] > rpm_median)]
fast_production_params = {}
for col in FEATURE_COLS:
    fast_production_params[col] = round(float(fast_df[col].mean()), 2)

# C) Kaliteli üretim parametreleri
quality_df = df[(df[TARGET_COL] == 0) & (df['Type'] == 'H')]
quality_production_params = {}
for col in FEATURE_COLS:
    quality_production_params[col] = round(float(quality_df[col].mean()), 2)

# D) Tehlike bölgesi
failure_df = df[df[TARGET_COL] == 1]
danger_zone = {}
for col in FEATURE_COLS:
    danger_zone[col] = {
        'mean': round(float(failure_df[col].mean()), 2),
        'q75': round(float(failure_df[col].quantile(0.75)), 2)
    }
failure_type_counts = {ft: int(df[ft].sum()) for ft in FAILURE_TYPES}
top_failure_type = max(failure_type_counts, key=failure_type_counts.get)
danger_zone['top_failure_type'] = top_failure_type
danger_zone['failure_type_counts'] = failure_type_counts

# E) Kritik eşikler
critical_diff = {}
for col in FEATURE_COLS:
    mean_fail = failure_df[col].mean()
    mean_normal = normal_df[col].mean()
    critical_diff[col] = round(abs(float(mean_fail - mean_normal)), 2)
sorted_critical = sorted(critical_diff.items(), key=lambda x: x[1], reverse=True)
top3 = [s[0] for s in sorted_critical[:3]]
critical_thresholds = {
    'top3_features': top3,
    'differences': {col: critical_diff[col] for col in FEATURE_COLS}
}

# Dataset istatistikleri
dataset_stats = {
    'total_rows': int(len(df)),
    'failure_rate': round(float(df[TARGET_COL].mean() * 100), 2),
    'failure_count': int(df[TARGET_COL].sum()),
    'type_distribution': {t: int((df['Type'] == t).sum()) for t in ['L', 'M', 'H']},
    'failure_by_type': failure_type_counts
}

# ─────────────────────────── 7. JSON KAYDET ───────────────────────────
print("[7/8] model_info.json kaydediliyor...")
model_info = {
    'best_model': best_name,
    'metrics': {
        name: {k: v for k, v in res.items() if k in ['accuracy', 'precision', 'recall', 'f1', 'auc']}
        for name, res in results.items()
    },
    'features': all_feature_cols,
    'feature_importance': {
        'RandomForest': {k: round(float(v), 4) for k, v in fi_rf.items()},
        'XGBoost': {k: round(float(v), 4) for k, v in fi_xgb.items()}
    },
    'dataset_stats': dataset_stats,
    'optimal_ranges': optimal_ranges,
    'fast_production_params': fast_production_params,
    'quality_production_params': quality_production_params,
    'danger_zone': danger_zone,
    'critical_thresholds': critical_thresholds,
    'trained_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
}

with open(INFO_PATH, 'w', encoding='utf-8') as f:
    json.dump(model_info, f, indent=2, ensure_ascii=False)

# Model ve scaler kaydet
joblib.dump(best_model, MODEL_PATH)
joblib.dump(scaler, SCALER_PATH)
print(f"   → {INFO_PATH}, {MODEL_PATH}, {SCALER_PATH} kaydedildi")

# ─────────────────────────── 8. TERMİNAL ÇIKTISI ───────────────────────────
print("\n[8/8] Sonuç Tablosu:")
print("=" * 70)
header = f"{'Model':<22} {'Accuracy':>9} {'Precision':>10} {'Recall':>8} {'F1':>8} {'AUC':>8}"
print(header)
print("-" * 70)
for name, res in results.items():
    marker = " ⭐" if name == best_name else ""
    row = (f"{name:<22} {res['accuracy']:>9.4f} {res['precision']:>10.4f} "
           f"{res['recall']:>8.4f} {res['f1']:>8.4f} {res['auc']:>8.4f}{marker}")
    print(row)
print("-" * 70)
print(f"\n✅ En iyi model: {best_name} (AUC: {results[best_name]['auc']:.4f})")
print(f"📊 Veri seti: {dataset_stats['total_rows']} kayıt, "
      f"arıza oranı: %{dataset_stats['failure_rate']:.1f}")
print(f"⚠️  En sık arıza tipi: {top_failure_type} "
      f"({failure_type_counts[top_failure_type]} kez)")
print(f"🔍 En kritik 3 parametre: {', '.join(top3)}")
print(f"\n📁 Çıktılar: {MODEL_PATH}, {SCALER_PATH}, {INFO_PATH}, {CHART_PATH}")
print("=" * 70)
print("Sonraki adım: python app.py")
