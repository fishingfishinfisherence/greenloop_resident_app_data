# Green Loop — HK Recycling Gap Dashboard

## Quick Start (macOS / Linux)

```bash
chmod +x run.sh
./run.sh
```

This will automatically create a virtual environment, install dependencies, and launch the dashboard.

## Quick Start (Windows)

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Manual Setup (any OS)

```bash
python3 -m venv .venv
source .venv/bin/activate   # macOS/Linux
# .venv\Scripts\activate    # Windows

pip install -r requirements.txt
streamlit run app.py
```

The dashboard will open at http://localhost:8501.

## Two Versions

- `app.py` — English version
- `app_tc.py` — Traditional Chinese version (繁體中文)

To run the TC version directly: `streamlit run app_tc.py`

## Requirements

- Python 3.9+
- ~500MB disk space for dependencies (geopandas, folium, plotly, etc.)

## About

CUHK Data Hack 2026 — From Quantity to Efficiency in Recycling.

Four-section story: **The Need → Diagnosis → Three-Phase Plan → Cost & Impact**.
