"""
Flask Web Application: Crop Yield Prediction Using Climate and Soil Parameters
Serves the prediction form (/), exploratory insights & model comparison (/insights),
and methodology/about page (/about).
"""

import json
import os
import pickle
from typing import Any
import pandas as pd
from flask import Flask, render_template, request

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "crop_yield.csv")
MODEL_PATH = os.path.join(BASE_DIR, "model.pkl")
METRICS_PATH = os.path.join(BASE_DIR, "metrics.json")


def load_resources() -> tuple[pd.DataFrame, Any, dict]:
    """Load cleaned dataset, trained pipeline, and model metrics at startup."""
    if not os.path.exists(MODEL_PATH) or not os.path.exists(METRICS_PATH):
        import train_model

        train_model.main()

    df = pd.read_csv(DATA_PATH).drop_duplicates().copy()
    assert isinstance(df, pd.DataFrame)
    for col in ["Crop", "Season", "State"]:
        df[col] = _series(df, col).astype(str).str.strip()

    with open(MODEL_PATH, "rb") as f:
        model = pickle.load(f)

    with open(METRICS_PATH, "r", encoding="utf-8") as f:
        metrics = json.load(f)

    return df, model, metrics


def _series(df: pd.DataFrame, col: str) -> pd.Series:
    """Return a single DataFrame column explicitly narrowed to pd.Series."""
    series = df[col]
    assert isinstance(series, pd.Series)
    return series


def build_dataset_stats(df: pd.DataFrame) -> dict:
    """Compute summary ranges directly from crop_yield.csv for form hints and cards."""
    return {
        "total_rows": len(df),
        "num_crops": _series(df, "Crop").nunique(),
        "num_seasons": _series(df, "Season").nunique(),
        "num_states": _series(df, "State").nunique(),
        "year_min": int(_series(df, "Crop_Year").to_numpy().min()),
        "year_max": int(_series(df, "Crop_Year").to_numpy().max()),
        "area_min": round(float(_series(df, "Area").to_numpy().min()), 2),
        "area_max": round(float(_series(df, "Area").to_numpy().max()), 2),
        "rain_min": round(float(_series(df, "Annual_Rainfall").to_numpy().min()), 2),
        "rain_max": round(float(_series(df, "Annual_Rainfall").to_numpy().max()), 2),
        "fert_min": round(float(_series(df, "Fertilizer").to_numpy().min()), 2),
        "fert_max": round(float(_series(df, "Fertilizer").to_numpy().max()), 2),
        "pest_min": round(float(_series(df, "Pesticide").to_numpy().min()), 2),
        "pest_max": round(float(_series(df, "Pesticide").to_numpy().max()), 2),
    }


def build_sample_input(df: pd.DataFrame) -> dict:
    """Pick a real sample record from crop_yield.csv for the 'Load Sample Row' button."""
    rice_rows = df[(_series(df, "Crop") == "Rice") & (_series(df, "Season") == "Kharif")]
    assert isinstance(rice_rows, pd.DataFrame)
    row = rice_rows.iloc[0] if not rice_rows.empty else df.iloc[0]
    assert isinstance(row, pd.Series)
    row_dict = row.to_dict()
    return {
        "Crop": str(row_dict["Crop"]),
        "Season": str(row_dict["Season"]),
        "State": str(row_dict["State"]),
        "Crop_Year": int(row_dict["Crop_Year"]),
        "Area": round(float(row_dict["Area"]), 2),
        "Annual_Rainfall": round(float(row_dict["Annual_Rainfall"]), 2),
        "Fertilizer": round(float(row_dict["Fertilizer"]), 2),
        "Pesticide": round(float(row_dict["Pesticide"]), 2),
    }


def build_insights_data(df: pd.DataFrame) -> dict:
    """Aggregate chart series for the Insights page directly from crop_yield.csv."""
    df_no_coconut = df[_series(df, "Crop") != "Coconut"]
    assert isinstance(df_no_coconut, pd.DataFrame)

    def top_group_series(frame: pd.DataFrame, col: str, limit: int | None = None) -> dict:
        grouped_raw = frame.groupby(col)["Yield"].mean()
        assert isinstance(grouped_raw, pd.Series)
        grouped = grouped_raw.sort_values(ascending=False)
        assert isinstance(grouped, pd.Series)
        if limit is not None:
            grouped = grouped.head(limit)
        return {
            "labels": grouped.index.tolist(),
            "values": [round(float(v), 4) for v in grouped.to_numpy().tolist()],
        }

    def rainfall_sample(frame: pd.DataFrame, n: int = 500) -> list[dict]:
        sample = frame.sample(n=min(n, len(frame)), random_state=42)
        points = []
        for _, r in sample.iterrows():
            r_dict = r.to_dict()
            points.append({
                "x": round(float(r_dict["Annual_Rainfall"]), 2),
                "y": round(float(r_dict["Yield"]), 4),
                "crop": str(r_dict["Crop"]),
            })
        return points

    return {
        "crop_all": top_group_series(df, "Crop", limit=12),
        "crop_excl": top_group_series(df_no_coconut, "Crop", limit=12),
        "state_all": top_group_series(df, "State", limit=15),
        "state_excl": top_group_series(df_no_coconut, "State", limit=15),
        "season_all": top_group_series(df, "Season", limit=None),
        "season_excl": top_group_series(df_no_coconut, "Season", limit=None),
        "rainfall_all": rainfall_sample(df, n=500),
        "rainfall_excl": rainfall_sample(df_no_coconut, n=500),
    }


# Load and cache data/model at app startup
DF, MODEL, METRICS = load_resources()
CROPS = sorted(_series(DF, "Crop").unique().tolist())
SEASONS = sorted(_series(DF, "Season").unique().tolist())
STATES = sorted(_series(DF, "State").unique().tolist())
DATASET_STATS = build_dataset_stats(DF)
SAMPLE_INPUT = build_sample_input(DF)
INSIGHTS_DATA = build_insights_data(DF)
BEST_METRICS = next(
    (m for m in METRICS["models"] if m["name"] == METRICS["best_model"]),
    METRICS["models"][0],
)


@app.route("/", methods=["GET", "POST"])
def index():
    form_data: dict[str, str] = {}
    errors: list[str] = []
    prediction: float | None = None
    context_stats: dict[str, float | int | None] = {
        "crop_avg": None,
        "crop_state_avg": None,
        "crop_state_count": 0,
    }

    if request.method == "POST":
        # Keep raw submitted values so the form stays filled after submit
        fields = [
            "Crop", "Season", "State", "Crop_Year",
            "Area", "Annual_Rainfall", "Fertilizer", "Pesticide",
        ]
        form_data = {field: request.form.get(field, "").strip() for field in fields}

        crop = form_data["Crop"]
        season = form_data["Season"]
        state = form_data["State"]

        if crop not in CROPS:
            errors.append("Please select a valid Crop from the dropdown.")
        if season not in SEASONS:
            errors.append("Please select a valid Season from the dropdown.")
        if state not in STATES:
            errors.append("Please select a valid State from the dropdown.")

        parsed: dict[str, float | int] = {}
        try:
            crop_year = int(form_data["Crop_Year"])
            if not (1900 <= crop_year <= 2100):
                errors.append("Crop Year must be between 1900 and 2100.")
            parsed["Crop_Year"] = crop_year
        except ValueError:
            errors.append("Crop Year must be a valid whole number.")

        numeric_rules = [
            ("Area", "Area", True),
            ("Annual_Rainfall", "Annual Rainfall", False),
            ("Fertilizer", "Fertilizer", False),
            ("Pesticide", "Pesticide", False),
        ]
        for key, label, strictly_positive in numeric_rules:
            try:
                val = float(form_data[key])
                if strictly_positive and val <= 0:
                    errors.append(f"{label} must be greater than 0.")
                elif not strictly_positive and val < 0:
                    errors.append(f"{label} cannot be negative.")
                parsed[key] = val
            except ValueError:
                errors.append(f"{label} must be a valid number.")

        if not errors:
            input_df = pd.DataFrame([{
                "Crop": crop,
                "Season": season,
                "State": state,
                "Crop_Year": parsed["Crop_Year"],
                "Area": parsed["Area"],
                "Annual_Rainfall": parsed["Annual_Rainfall"],
                "Fertilizer": parsed["Fertilizer"],
                "Pesticide": parsed["Pesticide"],
            }])

            raw_pred = float(MODEL.predict(input_df)[0])
            prediction = max(0.0, raw_pred)

            # Historical context from the dataset for comparison
            crop_slice = DF[_series(DF, "Crop") == crop]
            assert isinstance(crop_slice, pd.DataFrame)
            if not crop_slice.empty:
                context_stats["crop_avg"] = float(_series(crop_slice, "Yield").mean())

            crop_state_slice = crop_slice[_series(crop_slice, "State") == state]
            assert isinstance(crop_state_slice, pd.DataFrame)
            if not crop_state_slice.empty:
                context_stats["crop_state_avg"] = float(_series(crop_state_slice, "Yield").mean())
                context_stats["crop_state_count"] = len(crop_state_slice)

    return render_template(
        "index.html",
        active_page="predict",
        crops=CROPS,
        seasons=SEASONS,
        states=STATES,
        form_data=form_data,
        errors=errors,
        prediction=prediction,
        context_stats=context_stats,
        dataset_stats=DATASET_STATS,
        sample_input=SAMPLE_INPUT,
        metrics=METRICS,
        best_metrics=BEST_METRICS,
    )


@app.route("/insights")
def insights():
    return render_template(
        "insights.html",
        active_page="insights",
        metrics=METRICS,
        insights_data=INSIGHTS_DATA,
    )


@app.route("/about")
def about():
    return render_template(
        "about.html",
        active_page="about",
        dataset_stats=DATASET_STATS,
        metrics=METRICS,
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="127.0.0.1", port=port, debug=False)
