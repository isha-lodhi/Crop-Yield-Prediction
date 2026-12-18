# Crop Yield Prediction Using Climate and Soil Parameters

A Flask + scikit-learn web application for the college project **"Crop Yield Prediction Using Climate and Soil Parameters"** (*Predictive Analytics and Modelling using Python*).

## Project Structure

- `crop_yield.csv` — Agricultural dataset (19,689 rows, 55 crops, 6 seasons, 30 states, years 1997–2020)
- `train_model.py` — Cleans data, prevents leakage, trains and compares 4 regression pipelines, and saves `model.pkl` and `metrics.json`
- `model.pkl` — Best trained scikit-learn `Pipeline` (`ColumnTransformer` + estimator)
- `metrics.json` — Model comparison scores (`R2`, `MAE`, `RMSE`) and split metadata
- `app.py` — Flask web server (`/`, `/insights`, `/about`)
- `templates/` — Jinja2 HTML templates (`base.html`, `index.html`, `insights.html`, `about.html`)
- `static/` — Responsive CSS (`css/style.css`) and Chart.js frontend script (`js/insights.js`)
- `requirements.txt` — Python dependencies

## Data Cleaning & Modelling Highlights

1. **Leakage Prevention:** `Production` is excluded from features because `Yield` is derived directly from `Production / Area`.
2. **Empty Column Removal:** `Year` and `Average_Fahrenheit_Temperature` have 19,565 missing values out of 19,689 rows (99.37% empty) and are dropped.
3. **Text Normalization:** Extra whitespace is stripped from `Crop`, `Season`, and `State`.
4. **Unified Pipeline:** Numeric features (`Crop_Year`, `Area`, `Annual_Rainfall`, `Fertilizer`, `Pesticide`) are scaled with `StandardScaler`, and categorical features (`Crop`, `Season`, `State`) are encoded with `OneHotEncoder(handle_unknown="ignore")` inside a single `Pipeline`.
5. **Model Comparison (80/20 split, `random_state=42`):**
   - **Random Forest:** R² = `0.9801`, MAE = `9.6516`, RMSE = `126.3116` *(Best)*
   - **Decision Tree:** R² = `0.9595`, MAE = `11.3224`, RMSE = `180.1241`
   - **XGBoost:** R² = `0.9204`, MAE = `14.8665`, RMSE = `252.5437`
   - **Linear Regression:** R² = `0.8105`, MAE = `63.8849`, RMSE = `389.6808`

## How to Run

### Quick Launch on Windows (One-Click)
Double-click `Start_AgriYield.bat` in `e:\crop` (you can also right-click it → **Send to → Desktop (create shortcut)**). It starts the Flask server if it isn't running yet and opens `http://127.0.0.1:5000` in Chrome automatically.

### Manual Terminal Setup
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Train the model and generate `model.pkl` and `metrics.json`:
   ```bash
   python train_model.py
   ```

3. Start the Flask web app:
   ```bash
   python app.py
   ```

4. Open your browser and visit:
   `http://127.0.0.1:5000`

### Cloud Deployment (Railway / Render)
The repository includes a `Procfile` and `requirements.txt` (`gunicorn` on Linux), and `app.py` automatically runs `train_model.py` on startup if `model.pkl` is not present.
