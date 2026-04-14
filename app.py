from flask import Flask, render_template, request, jsonify
import pandas as pd
import numpy as np
import os
from datetime import datetime, timedelta
import json
from sklearn.linear_model import LinearRegression
import warnings
warnings.filterwarnings("ignore")

app = Flask(__name__)

# ── Config ────────────────
DATA_FILE   = "data.csv"
BUDGET_FILE = "budget.json"
COLUMNS     = ["date", "amount", "category", "description"]


_DATE_FORMATS = [
    "%d-%m-%Y",           
    "%Y-%m-%d",           
    "%Y-%m-%d %H:%M:%S",  
    "%d/%m/%Y",           
]

def _parse_date_safe(value):
    """
    Try every format in _DATE_FORMATS and return the first that succeeds.
    Returns pd.NaT if every attempt fails -- never raises.
    """
    for fmt in _DATE_FORMATS:
        try:
            return pd.Timestamp(datetime.strptime(str(value).strip(), fmt))
        except (ValueError, TypeError):
            continue
    return pd.NaT


def load_data() -> pd.DataFrame:
    """
    Load expense CSV, normalise all dates to DD-MM-YYYY, drop bad rows,
    and return a clean DataFrame with a real datetime 'date' column.
    """
    if not os.path.exists(DATA_FILE):
        pd.DataFrame(columns=COLUMNS).to_csv(DATA_FILE, index=False)
        return pd.DataFrame(columns=COLUMNS)

    df = pd.read_csv(DATA_FILE)

    if df.empty:
        return df

    # FIX (a): row-by-row parsing tolerates mixed formats
    df["date"] = df["date"].apply(_parse_date_safe)

    # FIX (b): drop rows whose date is still NaT -- they would produce
    #          NaN in the JSON response and crash the browser
    bad = df["date"].isna().sum()
    if bad:
        print(f"[load_data] WARNING: dropped {bad} row(s) with unrecognisable dates.")
    df = df.dropna(subset=["date"]).reset_index(drop=True)

    # FIX (c): rewrite CSV so old formats converge to DD-MM-YYYY
    if not df.empty:
        to_save = df.copy()
        to_save["date"] = to_save["date"].dt.strftime("%d-%m-%Y")
        to_save.to_csv(DATA_FILE, index=False)

    # FIX (d): coerce bad amounts to 0, never NaN
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)

    return df


def normalise_date_to_ddmmyyyy(raw: str) -> str:
    """
    Accept any supported format and return a DD-MM-YYYY string.
    Falls back to today if parsing fails.
    """
    parsed = _parse_date_safe(raw)
    if parsed is pd.NaT:
        print(f"[normalise_date] Cannot parse '{raw}' -- using today.")
        parsed = pd.Timestamp(datetime.now())
    return parsed.strftime("%d-%m-%Y")


def save_expense(date: str, amount: float, category: str, description: str):
    """
    Append a new expense to the CSV, always storing the date as DD-MM-YYYY.
    Reads the raw CSV (bypassing load_data) to avoid a normalisation loop.
    """
    canonical = normalise_date_to_ddmmyyyy(date)

    existing = pd.read_csv(DATA_FILE) if os.path.exists(DATA_FILE) \
               else pd.DataFrame(columns=COLUMNS)

    new_row = pd.DataFrame([{
        "date":        canonical,
        "amount":      amount,
        "category":    category,
        "description": description,
    }])

    pd.concat([existing, new_row], ignore_index=True).to_csv(DATA_FILE, index=False)


# ── Budget helpers ────────────────────────────────────────────────────────────

def load_budget() -> float:
    if not os.path.exists(BUDGET_FILE):
        return 0.0
    with open(BUDGET_FILE) as f:
        return float(json.load(f).get("budget", 0))

def save_budget(amount: float):
    with open(BUDGET_FILE, "w") as f:
        json.dump({"budget": amount}, f)

def _sanitise_for_json(obj):
    """Recursively replace float NaN/Infinity with None (JSON null)."""
    if isinstance(obj, dict):
        return {k: _sanitise_for_json(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_sanitise_for_json(v) for v in obj]
    if isinstance(obj, float):
        if obj != obj:                              # NaN  (NaN != NaN is True)
            return None
        if obj in (float("inf"), float("-inf")):    # Infinity
            return None
    return obj


# ── Summary computation ───────────────────────────────────────────────────────

def compute_summary(df: pd.DataFrame) -> dict:
    """Build the full summary dict consumed by the frontend."""
    if df.empty:
        return _empty_summary()

    now = datetime.now()
    current_month = now.strftime("%Y-%m")
    prev_month    = (now.replace(day=1) - timedelta(days=1)).strftime("%Y-%m")

    df = df.copy()
    df["month"] = df["date"].dt.strftime("%Y-%m")

    total_expense   = float(df["amount"].sum())
    monthly_df      = df[df["month"] == current_month]
    monthly_expense = float(monthly_df["amount"].sum())
    prev_expense    = float(df[df["month"] == prev_month]["amount"].sum())

    cat_totals    = df.groupby("category")["amount"].sum().sort_values(ascending=False)
    category_data = {k: round(float(v), 2) for k, v in cat_totals.items()}

    monthly_totals = df.groupby("month")["amount"].sum().sort_index()
    monthly_data   = {k: round(float(v), 2) for k, v in monthly_totals.items()}

    prediction     = predict_next_expense(df)
    top_category   = cat_totals.index[0] if not cat_totals.empty else "N/A"
    top_cat_amount = float(cat_totals.iloc[0]) if not cat_totals.empty else 0

    delta_pct = round(((monthly_expense - prev_expense) / prev_expense) * 100, 1) \
                if prev_expense > 0 else 0.0

    budget      = load_budget()
    budget_left = round(budget - monthly_expense, 2) if budget > 0 else None
    alerts      = build_alerts(df, budget, monthly_expense, current_month)

    recent = (
        df.sort_values("date", ascending=False)
        .head(8)[["date", "amount", "category", "description"]]
        .copy()
    )
    recent["date"] = recent["date"].dt.strftime("%d-%m-%Y")   # display in DD-MM-YYYY
    recent_list = recent.to_dict(orient="records")

    return {
        "total_expense":        round(total_expense, 2),
        "monthly_expense":      round(monthly_expense, 2),
        "prev_monthly_expense": round(prev_expense, 2),
        "delta_pct":            delta_pct,
        "category_data":        category_data,
        "monthly_data":         monthly_data,
        "top_category":         top_category,
        "top_category_amount":  round(top_cat_amount, 2),
        "prediction":           prediction,
        "budget":               budget,
        "budget_left":          budget_left,
        "alerts":               alerts,
        "recent":               recent_list,
        "current_month":        now.strftime("%B %Y"),
    }


def _empty_summary() -> dict:
    return {
        "total_expense":        0,
        "monthly_expense":      0,
        "prev_monthly_expense": 0,
        "delta_pct":            0,
        "category_data":        {},
        "monthly_data":         {},
        "top_category":         "N/A",
        "top_category_amount":  0,
        "prediction":           None,
        "budget":               load_budget(),
        "budget_left":          None,
        "alerts":               [],
        "recent":               [],
        "current_month":        datetime.now().strftime("%B %Y"),
    }


def predict_next_expense(df: pd.DataFrame):
    """Linear regression on monthly totals. Returns None if < 2 months of data."""
    df = df.copy()
    df["month"]  = df["date"].dt.strftime("%Y-%m")
    monthly      = df.groupby("month")["amount"].sum().reset_index().sort_values("month")

    if len(monthly) < 2:
        return None

    X = np.arange(len(monthly)).reshape(-1, 1)
    y = monthly["amount"].values

    model = LinearRegression()
    model.fit(X, y)
    pred = model.predict([[len(monthly)]])[0]
    return round(float(max(pred, 0)), 2)


def build_alerts(df: pd.DataFrame, budget: float,
                 monthly_expense: float, current_month: str) -> list:
    alerts = []

    if budget > 0 and monthly_expense > budget:
        alerts.append({
            "type": "danger", "icon": "🚨",
            "msg": f"Budget exceeded by Rs.{monthly_expense - budget:,.0f} this month!",
        })
    elif budget > 0 and monthly_expense >= budget * 0.85:
        alerts.append({
            "type": "warning", "icon": "⚠️",
            "msg": f"You have used {(monthly_expense / budget * 100):.0f}% of your budget.",
        })

    monthly_df = df[df["date"].dt.strftime("%Y-%m") == current_month]
    if not monthly_df.empty:
        cat_share = monthly_df.groupby("category")["amount"].sum()
        total_m   = cat_share.sum()
        for cat, amt in cat_share.items():
            if total_m > 0 and (amt / total_m) > 0.4:
                alerts.append({
                    "type": "warning", "icon": "💸",
                    "msg": f"You are overspending on {cat} "
                           f"({(amt / total_m * 100):.0f}% of monthly spend).",
                })

    return alerts


# ── Routes ────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/add", methods=["POST"])
def add_expense():
    """Accept a new expense via POST (JSON body or HTML form data)."""
    payload = request.get_json(silent=True) or request.form
    try:
        raw_date    = payload.get("date") or datetime.now().strftime("%Y-%m-%d")
        amount      = float(payload.get("amount", 0))
        category    = payload.get("category", "Other").strip()
        description = payload.get("description", "").strip()

        if amount <= 0:
            return jsonify({"success": False, "error": "Amount must be positive."}), 400

        # save_expense normalises raw_date to DD-MM-YYYY before writing
        save_expense(raw_date, amount, category, description)
        return jsonify({"success": True, "message": "Expense added successfully."})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/data")
def get_data():
    """Return complete summary JSON for the dashboard."""
    df      = load_data()
    summary = compute_summary(df)
    clean   = _sanitise_for_json(summary)   # NaN/Inf -> None (JSON null)
    return jsonify(clean)


@app.route("/set-budget", methods=["POST"])
def set_budget():
    payload = request.get_json(silent=True) or request.form
    try:
        save_budget(float(payload.get("budget", 0)))
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True, port=5000)
