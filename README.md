# 🏭 ForgePulse — Industrial Digital Twin & xAI Platform

[🇹🇷 Türkçe README için tıklayın](README_tr.md)

<p align="center">
  <em>An end-to-end Machine Learning Engineering pipeline for predictive maintenance. Powered by <strong>XGBoost</strong>, <strong>Explainable AI (LIME & SHAP)</strong>, and <strong>Groq LLaMA 4</strong>, achieving <strong>97.3% AUC</strong> in failure prediction.</em>
</p>

---

## 🏗️ Architecture & Engineering Vision

**ForgePulse** is designed as a production-grade predictive maintenance ecosystem. It demonstrates best practices in **Model Training, Deployment, and Explainability (xAI)**, transforming raw sensor telemetry into actionable intelligence.

![ForgePulse Dashboard Overview](media/image1.png)

### Key Engineering Highlights:
- **Decoupled Service Architecture:** A Nuxt 3 (Vue) SPA frontend consuming a Dockerized Flask REST API.
- **Model Explainability (xAI):** Real-time inference interpretation using LIME and SHAP, bridging the gap between black-box predictions and operator trust.
- **Generative AI Integration:** Low-latency prompt orchestration via Groq LLaMA 4 to translate complex probabilities into engineering directives.

---

## 📊 Data Engineering & Preprocessing

The model is trained on the **UCI Machine Learning AI4I 2020** dataset, representing 10,000 data points of industrial milling machine telemetry.

### Feature Engineering Pipeline:
1. **Categorical Encoding:** The `Type` variable (L, M, H) is mapped to ordinal numeric weights corresponding to material quality.
2. **Dimensionality Reduction:** Non-predictive identifiers (`UDI`, `Product ID`) are stripped to prevent data leakage.
3. **Scaling:** Continuous variables are standardized using `StandardScaler` to ensure uniform gradient descent and distance calculations across features with varying magnitudes (e.g., RPM vs. Temperature).
4. **Target Variable Analysis:** The target `Machine failure` exhibits severe class imbalance (3.39% failure rate), necessitating specialized metric evaluation (F1-Score, ROC-AUC) over raw accuracy.

---

## 🧠 Machine Learning Engine

Three baseline models (Logistic Regression, Random Forest, XGBoost) were evaluated. **XGBoost** was selected as the production model due to its robust handling of non-linear relationships and built-in regularization.

### Performance Metrics (XGBoost)
| Metric | Score | ML Engineering Context |
|---|---|---|
| **Accuracy** | **98.70%** | Baseline correctness, though deceptive due to class imbalance. |
| **Precision** | **88.89%** | High confidence in positive predictions (minimizes false alarms/downtime). |
| **Recall** | **70.59%** | Acceptable sensitivity to actual failures; threshold tuning can optimize this. |
| **F1 Score** | **78.69%** | Harmonic mean proving the model's resilience against the imbalanced target. |
| **ROC-AUC** | **97.27%** | Exceptional separability between nominal and failure states. |

### Explainable AI (xAI) Pipeline 🧠✨
Black-box models are unacceptable in safety-critical industrial environments. ForgePulse implements a dedicated **xAI Diagnostics Layer**:

![xAI Dashboard - LIME and SHAP Visualization](media/xai_dashboard.png)

- **Local Interpretable Model-agnostic Explanations (LIME):** 
  Generates synthetic neighborhood data around the inference point to fit a linear surrogate model. Outputs exact decision rules (e.g., `Torque [Nm] > 46.80`) and their discrete probabilistic weights.
- **SHapley Additive exPlanations (SHAP):** 
  Leverages Game Theory to calculate the exact marginal contribution of each feature. The Flask API runs a `KernelExplainer` against a background dataset to compute real-time Shapley values, rendering the exact mathematical deviation from the expected baseline risk.

---

## ⚙️ System Architecture & MLOps

```mermaid
graph TD;
    Client[Nuxt 3 SPA] -->|HTTP POST /api/predict| API[Flask REST API];
    Client -->|HTTP POST /api/explain| API;
    API --> Model[XGBoost Booster];
    API --> Scaler[StandardScaler];
    API --> Explainer[LIME & SHAP Explainers];
    Client -->|LLaMA 4 System Prompts| Groq[Groq API];
    
    subgraph Docker Infrastructure
    API
    end
```

### Artifact Management
The training script (`tahmin.py`) serializes the finalized pipeline artifacts using `joblib`:
- `best_model.pkl`: The compiled XGBoost booster.
- `scaler.pkl`: The fitted preprocessing scaler.
- `model_info.json`: Extracted dataset statistics and optimal operation bounds.

---

## 🚀 Quick Start (Dockerized Deployment)

The repository is fully Dockerized for immediate CI/CD deployment or local testing.

### 1. Launch with Docker Compose (Recommended) 🐳
Ensure Docker is installed, then build and spin up the containers:
```bash
docker compose up -d --build
```
- **Nuxt Dashboard:** `http://localhost:3000`
- **Flask Backend API:** `http://localhost:5000`

### 2. Manual Installation
If you prefer running the stack natively:

**Backend:**
```bash
pip install -r requirements.txt
python tahmin.py  # Generates .pkl artifacts
python app.py     # Starts API on port 5000
```
**Frontend:**
```bash
cd frontend
npm install
npm run dev       # Starts dev server
```

*(Note: Provide a valid `GROQ_API_KEY` via the UI header to enable generative engineering insights).*

---

<p align="center">
  <strong>ForgePulse Digital Twin MVP</strong> · Crafted for Data Engineers & ML Practitioners
</p>
