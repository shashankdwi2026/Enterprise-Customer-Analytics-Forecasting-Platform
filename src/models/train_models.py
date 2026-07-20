import json
import math

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, mean_absolute_error, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from src.project_paths import GOLD_DIR, MODEL_DIR, REPORT_DIR, ensure_project_dirs


def train_churn_model():
    customers = pd.read_csv(GOLD_DIR / "customer_360.csv", low_memory=False)
    features = [
        "age",
        "income",
        "frequency",
        "monetary_value",
        "average_order_value",
        "return_rate",
        "customer_tenure_days",
        "support_tickets",
        "avg_rating",
        "avg_satisfaction",
    ]
    model_df = customers[["customer_id", "churn_label"] + features].copy()
    for col in features:
        model_df[col] = pd.to_numeric(model_df[col], errors="coerce")
    model_df = model_df.fillna(model_df.median(numeric_only=True))
    X = model_df[features]
    y = model_df["churn_label"].astype(int)
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42, stratify=y)

    models = {
        "Logistic Regression": Pipeline([("scale", StandardScaler()), ("model", LogisticRegression(max_iter=1000, class_weight="balanced"))]),
        "Random Forest": RandomForestClassifier(n_estimators=120, max_depth=10, random_state=42, class_weight="balanced_subsample", n_jobs=-1),
    }
    metric_rows = []
    best_name = None
    best_model = None
    best_auc = -1
    for name, model in models.items():
        model.fit(X_train, y_train)
        pred = model.predict(X_test)
        proba = model.predict_proba(X_test)[:, 1]
        auc = roc_auc_score(y_test, proba)
        metric_rows.append(
            {
                "model": name,
                "accuracy": accuracy_score(y_test, pred),
                "precision": precision_score(y_test, pred, zero_division=0),
                "recall": recall_score(y_test, pred, zero_division=0),
                "f1_score": f1_score(y_test, pred, zero_division=0),
                "roc_auc": auc,
            }
        )
        if auc > best_auc:
            best_auc = auc
            best_name = name
            best_model = model

    customers["churn_probability"] = best_model.predict_proba(X.fillna(0))[:, 1]
    customers["churn_risk_band"] = pd.cut(
        customers["churn_probability"],
        bins=[0, 0.35, 0.65, 1],
        labels=["Low", "Medium", "High"],
        include_lowest=True,
    ).astype(str)
    customers[["customer_id", "churn_probability", "churn_risk_band", "monetary_value", "frequency", "recency_days", "loyalty_tier"]].to_csv(
        GOLD_DIR / "churn_predictions.csv", index=False
    )
    pd.DataFrame(metric_rows).to_csv(MODEL_DIR / "churn_model_metrics.csv", index=False)
    return best_name, metric_rows


def build_sales_forecast():
    monthly = pd.read_csv(GOLD_DIR / "monthly_sales.csv")
    monthly["month_date"] = pd.to_datetime(monthly["month"] + "-01")
    monthly = monthly.sort_values("month_date")
    monthly["month_index"] = np.arange(len(monthly))
    X = monthly[["month_index"]]
    y = monthly["revenue"]
    model = LinearRegression()
    model.fit(X, y)
    fitted = model.predict(X)
    mae = mean_absolute_error(y, fitted)
    rmse = math.sqrt(np.mean((y - fitted) ** 2))
    mape = float(np.mean(np.abs((y - fitted) / y.replace(0, np.nan))) * 100)

    future_rows = []
    last_month = monthly["month_date"].max()
    for i in range(1, 7):
        future_month = last_month + pd.DateOffset(months=i)
        index = len(monthly) + i - 1
        baseline = float(model.predict(pd.DataFrame({"month_index": [index]}))[0])
        seasonal = 1.18 if future_month.month in [11, 12] else 1.06 if future_month.month in [6, 7] else 1.0
        forecast = max(0, baseline * seasonal)
        future_rows.append({"month": future_month.strftime("%Y-%m"), "forecast_revenue": forecast, "model": "Linear Regression + seasonality"})
    pd.DataFrame(future_rows).to_csv(GOLD_DIR / "sales_forecast.csv", index=False)
    return {"model": "Linear Regression + seasonality", "mae": mae, "rmse": rmse, "mape": mape}


def main():
    ensure_project_dirs()
    best_name, churn_metrics = train_churn_model()
    forecast_metrics = build_sales_forecast()
    report = {
        "best_churn_model": best_name,
        "churn_metrics": churn_metrics,
        "sales_forecast_metrics": forecast_metrics,
    }
    (REPORT_DIR / "model_summary.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Best churn model: {best_name}")
    print(f"Sales forecast RMSE: {forecast_metrics['rmse']:.2f}")


if __name__ == "__main__":
    main()
