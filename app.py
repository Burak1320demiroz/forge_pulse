#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ForgePulse Dijital Üretim İkizi — Flask API Sunucusu
7 endpoint: status, model-info, dataset, chart, predict, optimization-analysis, media
"""

from flask import Flask, jsonify, request, send_file, send_from_directory
from flask_cors import CORS
import pandas as pd
import numpy as np
import joblib
import json
import os
import shap
from lime.lime_tabular import LimeTabularExplainer

app = Flask(__name__)
CORS(app)

lime_explainer = None
shap_explainer = None
all_feature_cols = ['Air temperature [K]', 'Process temperature [K]', 'Rotational speed [rpm]', 'Torque [Nm]', 'Tool wear [min]', 'Type_encoded']

# ─────────────────────────── YÜKLEME ───────────────────────────
DATA_DIR = "data"
MEDIA_DIR = "media"
MODEL_PATH = os.path.join(DATA_DIR, "best_model.pkl")
SCALER_PATH = os.path.join(DATA_DIR, "scaler.pkl")
INFO_PATH = os.path.join(DATA_DIR, "model_info.json")
CHART_PATH = os.path.join(DATA_DIR, "model_comparison.png")
CSV_PATH = os.path.join(DATA_DIR, "ai4i2020.csv")

model = None
scaler = None
model_info = None

def load_resources():
    """Model, scaler, model_info, LIME ve SHAP explainer'ları yükle"""
    global model, scaler, model_info, lime_explainer, shap_explainer
    try:
        model = joblib.load(MODEL_PATH)
        scaler = joblib.load(SCALER_PATH)
        with open(INFO_PATH, 'r', encoding='utf-8') as f:
            model_info = json.load(f)
        print("✅ Model, scaler ve model_info başarıyla yüklendi.")
        print(f"   En iyi model: {model_info.get('best_model', '?')}")
        
        # Explainers initialization
        df = pd.read_csv(CSV_PATH)
        type_map = {'L': 0, 'M': 1, 'H': 2}
        df['Type_encoded'] = df['Type'].map(type_map)
        X = df[all_feature_cols].copy()
        
        lime_explainer = LimeTabularExplainer(
            training_data=np.array(X),
            feature_names=all_feature_cols,
            class_names=['Normal', 'Arıza'],
            mode='classification'
        )
        
        background = X.sample(50, random_state=42)
        background_scaled = scaler.transform(background)
        
        def predict_proba_class1(x):
            return model.predict_proba(x)[:, 1]
            
        shap_explainer = shap.KernelExplainer(predict_proba_class1, background_scaled)
        print("✅ LIME ve SHAP explainer'ları başarıyla hazırlandı.")
    except FileNotFoundError as e:
        print(f"⚠️  Dosya bulunamadı: {e}")
        print("   Önce 'python tahmin.py' çalıştırın!")
    except Exception as e:
        print(f"⚠️  Explainer hazırlama hatası: {e}")

load_resources()

# ─────────────────────────── ENDPOINT 1: STATUS ───────────────────────────
@app.route('/api/status', methods=['GET'])
def api_status():
    return jsonify({
        'status': 'ok',
        'model_loaded': model is not None,
        'best_model': model_info.get('best_model', 'N/A') if model_info else 'N/A'
    })

# ─────────────────────────── ENDPOINT 2: MODEL-INFO ───────────────────────────
@app.route('/api/model-info', methods=['GET'])
def api_model_info():
    if model_info is None:
        return jsonify({'error': 'model_info.json bulunamadı'}), 404
    return jsonify(model_info)

# ─────────────────────────── ENDPOINT 3: DATASET ───────────────────────────
@app.route('/api/dataset', methods=['GET'])
def api_dataset():
    try:
        df = pd.read_csv(CSV_PATH)
        cols = ['UDI', 'Type', 'Air temperature [K]', 'Process temperature [K]',
                'Rotational speed [rpm]', 'Torque [Nm]', 'Tool wear [min]', 'Machine failure']
        data = df[cols].head(200).to_dict(orient='records')
        return jsonify(data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ─────────────────────────── ENDPOINT 4: CHART ───────────────────────────
@app.route('/api/chart', methods=['GET'])
def api_chart():
    if os.path.exists(CHART_PATH):
        return send_file(CHART_PATH, mimetype='image/png')
    return jsonify({'error': 'Grafik bulunamadı'}), 404

# ─────────────────────────── ENDPOINT 5: PREDICT ───────────────────────────
@app.route('/api/predict', methods=['POST'])
def api_predict():
    if model is None or scaler is None:
        return jsonify({'error': 'Model yüklenmedi. Önce python tahmin.py çalıştırın.'}), 500

    data = request.get_json()
    if not data:
        return jsonify({'error': 'JSON body gerekli'}), 400

    try:
        # Type encode
        type_map = {'L': 0, 'M': 1, 'H': 2}
        type_val = type_map.get(data.get('type', 'M'), 1)

        features = np.array([[
            float(data.get('air_temp', 300)),
            float(data.get('process_temp', 310)),
            float(data.get('rpm', 1500)),
            float(data.get('torque', 40)),
            float(data.get('tool_wear', 100)),
            type_val
        ]])

        features_scaled = scaler.transform(features)
        prediction = int(model.predict(features_scaled)[0])
        probability = float(model.predict_proba(features_scaled)[0][1])

        # Risk seviyesi
        prob_pct = probability * 100
        if prob_pct < 30:
            risk = 'LOW'
        elif prob_pct < 60:
            risk = 'MEDIUM'
        elif prob_pct < 80:
            risk = 'HIGH'
        else:
            risk = 'CRITICAL'

        return jsonify({
            'failure_probability': round(probability, 4),
            'failure_prediction': prediction,
            'risk_level': risk,
            'model_used': model_info.get('best_model', 'N/A') if model_info else 'N/A'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ─────────────────────────── ENDPOINT 5B: EXPLAIN (LIME & SHAP) ───────────────────────────
@app.route('/api/explain', methods=['POST'])
def api_explain():
    if model is None or scaler is None or lime_explainer is None or shap_explainer is None:
        return jsonify({'error': 'Model veya explainer yüklenmedi. Önce python tahmin.py çalıştırın.'}), 500

    data = request.get_json()
    if not data:
        return jsonify({'error': 'JSON body gerekli'}), 400

    try:
        # Type encode
        type_map = {'L': 0, 'M': 1, 'H': 2}
        type_val = type_map.get(data.get('type', 'M'), 1)

        raw_instance = np.array([
            float(data.get('air_temp', 300)),
            float(data.get('process_temp', 310)),
            float(data.get('rpm', 1500)),
            float(data.get('torque', 40)),
            float(data.get('tool_wear', 100)),
            type_val
        ])

        # LIME Explanation
        def predict_fn_raw(x_raw):
            x_scaled = scaler.transform(x_raw)
            return model.predict_proba(x_scaled)

        exp = lime_explainer.explain_instance(
            data_row=raw_instance,
            predict_fn=predict_fn_raw,
            num_features=len(all_feature_cols)
        )
        lime_list = exp.as_list()

        # SHAP Explanation
        scaled_instance = scaler.transform(raw_instance.reshape(1, -1))
        shap_vals = shap_explainer.shap_values(scaled_instance)
        
        if isinstance(shap_vals, list):
            shap_class1 = shap_vals[1][0]
        else:
            if len(shap_vals.shape) == 2:
                shap_class1 = shap_vals[0]
            else:
                shap_class1 = shap_vals

        # Format SHAP explanation
        shap_explanation = {}
        for name, val in zip(all_feature_cols, shap_class1):
            shap_explanation[name] = float(val)

        base_value = float(shap_explainer.expected_value)

        return jsonify({
            'lime': lime_list,
            'shap': shap_explanation,
            'base_value': base_value
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ─────────────────────────── ENDPOINT 6: OPTİMİZASYON ANALİZİ ───────────────────────────
@app.route('/api/optimization-analysis', methods=['GET'])
def api_optimization():
    if model_info is None:
        return jsonify({'error': 'model_info.json bulunamadı'}), 404

    keys = ['optimal_ranges', 'fast_production_params',
            'quality_production_params', 'danger_zone', 'critical_thresholds']
    result = {k: model_info.get(k, {}) for k in keys}
    return jsonify(result)

# ─────────────────────────── ENDPOINT 7: MEDIA ───────────────────────────
@app.route('/media/<path:filename>', methods=['GET'])
def serve_media(filename):
    return send_from_directory(MEDIA_DIR, filename)

# ─────────────────────────── ANA SAYFA: index.html ───────────────────────────
@app.route('/', methods=['GET'])
def serve_index():
    return send_file('index.html')

# ─────────────────────────── ANA BAŞLATMA ───────────────────────────
if __name__ == '__main__':
    print("\n" + "=" * 50)
    print("  ForgePulse Flask API — port 5000")
    print("=" * 50)
    print("Endpointler:")
    print("  GET  /api/status")
    print("  GET  /api/model-info")
    print("  GET  /api/dataset")
    print("  GET  /api/chart")
    print("  POST /api/predict")
    print("  POST /api/explain")
    print("  GET  /api/optimization-analysis")
    print("  GET  /media/<filename>")
    print("=" * 50 + "\n")
    app.run(host='0.0.0.0', port=5000, debug=True)
