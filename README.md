# 🏭 ForgePulse — Digital Twin MVP

<p align="center">
  <em>Predictive maintenance powered by XGBoost and Groq LLaMA 4, achieving <strong>97.3% AUC accuracy</strong> in machine failure prediction.</em>
</p>

---

## 🚀 The ForgePulse Vision

In modern industrial environments, reactive maintenance leads to costly, unexpected downtime. **ForgePulse** transforms your production line into a proactive ecosystem. By acting as a **Digital Twin**, it continuously monitors 5 critical sensor parameters, predicts failures *before* they occur, and instantly identifies the risk levels to keep your operations running smoothly.

![ForgePulse Dashboard Overview](media/image1.png)

### Key Capabilities:
- **Predictive Analytics:** Transitions from reactive to predictive maintenance.
- **Risk Assessment:** Instantly visualizes risk levels from LOW to CRITICAL.
- **Actionable Insights:** Evaluates critical parameters such as RPM, Tool Wear, and Torque to empower decision-making.

---

## 📊 The Dataset — Real-world Engineering

Built upon the robust **UCI Machine Learning — AI4I 2020 Predictive Maintenance** dataset, ForgePulse is trained on industrial-grade metrics:

- **10,000 Total Records** representing a realistic manufacturing run.
- **14 Variables** (6 features, 1 target, 5 failure types, UDI, Product ID).
- **Realistic Anomaly Distribution** closely mirroring real factory setups with a 3.39% failure rate.

**Failure Types Indexed:**
- `HDF` (Heat Dissipation Failure) — The most common issue (115 occurrences)
- `OSF` (Overstrain Failure)
- `PWF` (Power Failure)
- `TWF` (Tool Wear Failure)
- `RNF` (Random Failure)

*(For a deep dive into the dataset, see `media/AI4I_2020_Anatomy.pdf`)*

---

## 🧠 Machine Learning Engine

ForgePulse runs three comparative models under the hood to ensure the utmost transparency, but its primary heartbeat is **XGBoost**.

### Why XGBoost? ⭐
As an ensemble algorithm that iteratively corrects errors, XGBoost proved to be the absolute best at separating healthy from faulty operations in our dataset.

| Metric    | Score      | What it Means |
|-----------|------------|---------------|
| **Accuracy**  | **98.70%** | The overall correctness of the model's predictions. |
| **Precision** | **88.89%** | When it predicts a failure, it is highly likely to be correct. |
| **Recall**    | **70.59%** | It successfully catches a large majority of actual failures. |
| **F1 Score**  | **78.69%** | A balanced measure of precision and recall. |
| **AUC**       | **97.27%** | Incredible capability to distinguish between normal and failing states. |

*(For comparison, Random Forest scores 96.24% AUC, and Logistic Regression scores 90.04% AUC).*

---

## 📐 System Architecture

ForgePulse is designed to be lightweight, incredibly fast, and independent of complex build tools. 

```mermaid
graph TD;
    User[User Browser / index.html] -->|HTTP Fetch| FlaskAPI[app.py / Flask API];
    FlaskAPI --> XGBoost[best_model.pkl];
    FlaskAPI --> Scaler[scaler.pkl];
    XGBoost --> Stats[model_info.json];
    Stats --> Data[ai4i2020.csv];
    FlaskAPI --> Groq[Groq API: LLaMA 4 Scout];
```

- **Frontend:** Single `index.html` file using vanilla JS/CSS. Zero build required.
- **Backend:** Flask API handling 7 endpoints for blazing fast inferences.
- **AI Integration:** Direct connection to the Groq API providing sub-second Turkish natural language evaluations for engineering insights.

---

## 🎛️ ForgePulse Dashboard Deep-Dive

The user interface isn't just about showing numbers; it's an interactive diagnostic tool.

### 1. Model Training Center
Compares performance metrics so the operator always knows the system's confidence.
![Model Training Results](media/model_egitim_sonucları.png)

### 2. Prediction Simulator
Tweak 5 distinct sliders to see real-time probability shifts, risk recalculations, and AI evaluation.
![Prediction Simulator](media/arıza_tahmin.png)

### 3. Simulation Scenarios & Optimization Guide
**Scenarios:** 6 distinct, pre-loaded configurations (e.g., *Tool Wear Alert*, *Nominal Operation*) for rapid demonstration and training.
**Optimization:** Automatically calculates the *Quality*, *Speed*, and *Danger* parameter zones based on the analyzed datasets.
![Scenarios and Optimization](media/hızlısilümasyon_uretimoptimizasyon.png)

### 4. Raw Data Table
A filterable view into the live dataset for verification, including critical parameters.
![Data and Parameters](media/kritikparamaetreler_hamveri.png)

### 5. Help & Documentation Modal
Integrated help system pulling from the dataset anatomy PDF to educate operators on the fly.
![Help and Documentation](media/yardım_dokumantasyon.png)

---

## ⚙️ Quick Start Guide

Want to run ForgePulse locally? It takes just four steps.

1. **Install Dependencies:**
   ```bash
   pip install flask flask-cors scikit-learn xgboost pandas numpy matplotlib seaborn joblib
   ```
2. **Train the Model (First time only):**
   ```bash
   python tahmin.py
   ```
   *This generates the `best_model.pkl`, scaler, and necessary JSON analytics.*
3. **Boot the API Server:**
   ```bash
   python app.py
   ```
   *The server runs locally on `http://localhost:5000`.*
4. **Launch the Dashboard:**
   Open `http://localhost:5000` in your browser!
   *(Remember to slot your free `GROQ_API_KEY` into the top of `index.html` for AI analysis).*

---

## 🗺️ Roadmap to the Future

| Version   | Feature                                | Status       |
|-----------|----------------------------------------|--------------|
| **V1**    | Core Prediction, Dashboard, AI Insight | ✅ Delivered |
| **V1.1**  | Anomaly Detection (Isolation Forest)   | 🔄 Planned   |
| **V2**    | RUL (Remaining Useful Life) Prediction | 🔄 Planned   |
| **V3**    | Live SCADA Integration                 | 📋 Backlog    |

---

<p align="center">
  <strong>ForgePulse Digital Twin MVP</strong> · Powered by Groq + Scikit-Learn + XGBoost
</p>
