"""
Model Training Script: Crop Yield Prediction Using Climate and Soil Parameters
Trains and compares Linear Regression, Decision Tree, Random Forest, and XGBoost
on crop_yield.csv, then saves the best scikit-learn Pipeline and evaluation metrics.
"""

import json
import os
import pickle
import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeRegressor
from xgboost import XGBRegressor

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "crop_yield.csv")
MODEL_PATH = os.path.join(BASE_DIR, "model.pkl")
METRICS_PATH = os.path.join(BASE_DIR, "metrics.json")


def load_and_clean_data(path: str):
    """Load dataset, remove empty/leaky columns, and clean text fields."""
    df = pd.read_csv(path)
    df = df.drop_duplicates().copy()

    # Strip leading/trailing whitespace from all text columns (e.g. 'Whole Year ', 'Coconut ')
    text_cols = df.select_dtypes(include=["object", "string"]).columns
    for col in text_cols:
        df[col] = df[col].astype(str).str.strip()

    # Drop columns that are mostly empty (>50% missing), such as Year and Average_Fahrenheit_Temperature
    missing_ratio = df.isnull().mean()
    empty_cols = missing_ratio[missing_ratio > 0.5].index.tolist()

    dropped_info = []
    for col in empty_cols:
        pct = round(float(missing_ratio[col]) * 100, 2)
        dropped_info.append({
            "column": col,
            "reason": f"Dropped because {pct}% of values are missing",
        })

    # Drop Production to prevent data leakage because Yield is derived from Production / Area
    if "Production" in df.columns:
        dropped_info.append({
            "column": "Production",
            "reason": "Dropped to prevent data leakage (Yield is derived from Production)",
        })

    cols_to_drop = list(set(empty_cols + (["Production"] if "Production" in df.columns else [])))
    df = df.drop(columns=cols_to_drop)

    return df, dropped_info


def main():
    print("Loading and cleaning dataset...")
    df, dropped_info = load_and_clean_data(DATA_PATH)

    target = "Yield"
    categorical_features = ["Crop", "Season", "State"]
    numeric_features = ["Crop_Year", "Area", "Annual_Rainfall", "Fertilizer", "Pesticide"]

    X = df[categorical_features + numeric_features]
    y = df[target]

    # 80/20 train-test split with fixed random_state for reproducibility
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    # Shared preprocessing: scale numeric inputs and one-hot encode categories
    preprocessor = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), numeric_features),
            ("cat", OneHotEncoder(handle_unknown="ignore"), categorical_features),
        ]
    )

    # Four regression models to compare
    models = {
        "Linear Regression": LinearRegression(),
        "Decision Tree": DecisionTreeRegressor(random_state=42),
        "Random Forest": RandomForestRegressor(
            n_estimators=100, random_state=42, n_jobs=-1
        ),
        "XGBoost": XGBRegressor(
            n_estimators=200,
            learning_rate=0.1,
            max_depth=6,
            random_state=42,
            n_jobs=-1,
        ),
    }

    results = []
    trained_pipelines = {}

    print(f"\nTraining on {len(X_train)} rows, testing on {len(X_test)} rows...\n")
    for name, estimator in models.items():
        # Combine preprocessing and estimator into a single Pipeline
        pipe = Pipeline(steps=[
            ("preprocessor", preprocessor),
            ("model", estimator),
        ])

        pipe.fit(X_train, y_train)
        preds = pipe.predict(X_test)

        r2 = float(r2_score(y_test, preds))
        mae = float(mean_absolute_error(y_test, preds))
        rmse = float(np.sqrt(mean_squared_error(y_test, preds)))

        results.append({
            "name": name,
            "r2": round(r2, 4),
            "mae": round(mae, 4),
            "rmse": round(rmse, 4),
        })
        trained_pipelines[name] = pipe
        print(f"{name:18s} | R2: {r2:.4f} | MAE: {mae:.4f} | RMSE: {rmse:.4f}")

    # Pick the model with the highest R2 score on the test split
    results.sort(key=lambda item: item["r2"], reverse=True)
    best_model_name = results[0]["name"]
    best_pipeline = trained_pipelines[best_model_name]

    # Save best pipeline as model.pkl
    with open(MODEL_PATH, "wb") as f:
        pickle.dump(best_pipeline, f)

    # Save metrics and experiment summary as metrics.json
    metrics_payload = {
        "best_model": best_model_name,
        "split": {
            "test_size": 0.2,
            "random_state": 42,
            "total_rows": len(df),
            "train_rows": len(X_train),
            "test_rows": len(X_test),
        },
        "features": {
            "categorical": categorical_features,
            "numeric": numeric_features,
        },
        "dropped_columns": dropped_info,
        "models": results,
    }

    with open(METRICS_PATH, "w", encoding="utf-8") as f:
        json.dump(metrics_payload, f, indent=2)

    print(f"\nBest Model: {best_model_name} (saved to {MODEL_PATH})")
    print(f"Metrics saved to {METRICS_PATH}")


if __name__ == "__main__":
    main()
