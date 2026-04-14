# 💸 Smart Expense Tracker with Prediction & Insights

A full-stack personal finance dashboard built with **Python / Flask**, **scikit-learn** ML predictions, **Chart.js** visualisations, and a polished lilac-pastel UI.

---

## ✨ Features
| Feature | Details |
|---|---|
| Add expenses | Date · Amount · Category · Description |
| Stat cards | Total, Monthly, Budget Left, AI Prediction |
| ML prediction | Linear Regression on monthly totals → next-month forecast |
| Charts | Doughnut (category split) + Bar (monthly trend) |
| Budget system | Set a monthly cap; track remaining budget |
| Smart alerts | Overspend by category, budget exceeded warnings |
| Recent transactions | Live scrollable transaction list |

---

## 🗂 Project Structure
```
expense_tracker/
├── app.py               # Flask backend (routes + ML + data processing)
├── data.csv             # Expense store (auto-created if missing)
├── budget.json          # Budget persistence (auto-created)
├── requirements.txt
├── templates/
│   └── index.html       # Single-page dashboard
└── static/
    ├── style.css        # Lilac neumorphic theme
    └── script.js        # Chart.js + API calls
```

---

## 🚀 Running the Project

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Start the Flask server
```bash
python app.py
```

### 3. Open in your browser
```
http://localhost:5000
```

---

## 🔌 API Routes
| Method | Route | Purpose |
|---|---|---|
| GET | `/` | Render dashboard |
| POST | `/add` | Add an expense (JSON body) |
| GET | `/data` | Full summary JSON |
| POST | `/set-budget` | Save monthly budget |

---

## 🤖 ML Details
- **Algorithm**: `sklearn.linear_model.LinearRegression`
- **Input**: Month index (0, 1, 2 …)
- **Target**: Monthly total spending
- **Output**: Predicted spend for the next calendar month
- Requires at least **2 months of data** to show a prediction.

---

## 🎨 Color Palette
| Token | Value |
|---|---|
| Background | `#f3eeff` |
| Card | `#ffffff` |
| Primary | `#a78bfa` |
| Accent | `#c4b5fd` |
| Text | `#2d2d2d` |
