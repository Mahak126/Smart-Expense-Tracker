/**
 * Smart Expense Tracker — Frontend Script
 * Handles: API calls, chart rendering, form submission, budget modal
 */

// ── Category colours ───────────────────────────────────────
const CAT_COLORS = {
  Food:          "#a78bfa",
  Transport:     "#60a5fa",
  Shopping:      "#f472b6",
  Utilities:     "#34d399",
  Entertainment: "#fbbf24",
  Health:        "#f87171",
  Education:     "#818cf8",
  Other:         "#94a3b8",
};

const DEFAULT_COLOR = "#c4b5fd";

function catColor(cat) {
  return CAT_COLORS[cat] || DEFAULT_COLOR;
}

// ── Chart instances 
let pieChart = null;
let barChart = null;



/** Format a number as Indian Rupees */
function rupee(n) {
  if (n === null || n === undefined) return "—";
  return "₹" + Number(n).toLocaleString("en-IN", {
    minimumFractionDigits: 0, maximumFractionDigits: 0,
  });
}

/** Show / hide an element */
function toggle(el, show) {
  el.classList.toggle("hidden", !show);
}

// ── Fetch summary data & update UI 

async function loadDashboard() {
  try {
    const res  = await fetch("/data");
    const data = await res.json();
    renderStats(data);
    renderCharts(data);
    renderAlerts(data.alerts);
    renderRecent(data.recent);
  } catch (err) {
    console.error("Dashboard load error:", err);
  }
}

function renderStats(data) {
  // Month badge
  document.getElementById("current-month-label").textContent = data.current_month || "";

  // Total
  document.getElementById("total-expense").textContent = rupee(data.total_expense);

  // Monthly + delta indicator
  document.getElementById("monthly-expense").textContent = rupee(data.monthly_expense);
  const deltaEl = document.getElementById("monthly-delta");
  if (data.delta_pct !== 0) {
    const up   = data.delta_pct > 0;
    const icon = up ? "▲" : "▼";
    const cls  = up ? "color:#f87171" : "color:#34d399";
    deltaEl.innerHTML = `<span style="${cls}">${icon} ${Math.abs(data.delta_pct)}%</span> vs last month`;
  } else {
    deltaEl.textContent = "vs last month";
  }

  // Budget left
  const budgetLeftEl  = document.getElementById("budget-left");
  const budgetSubEl   = document.getElementById("budget-sub");
  if (data.budget > 0) {
    budgetLeftEl.textContent = rupee(data.budget_left);
    const pct = ((data.budget_left / data.budget) * 100).toFixed(0);
    budgetSubEl.textContent  = `${pct}% of ₹${Number(data.budget).toLocaleString("en-IN")} budget`;
    budgetLeftEl.style.color = data.budget_left < 0 ? "#f87171" : "";
  } else {
    budgetLeftEl.textContent = "—";
    budgetSubEl.textContent  = "Set a budget to track";
  }

  // Prediction
  const predEl = document.getElementById("prediction-val");
  predEl.textContent = data.prediction !== null ? rupee(data.prediction) : "Need more data";

  // Top category
  document.getElementById("top-category").textContent =
    data.top_category !== "N/A"
      ? `${data.top_category}  ·  ${rupee(data.top_category_amount)}`
      : "No data yet";
}

// ── Charts 

function renderCharts(data) {
  renderPieChart(data.category_data);
  renderBarChart(data.monthly_data);
}

function renderPieChart(catData) {
  const labels  = Object.keys(catData);
  const values  = Object.values(catData);
  const colors  = labels.map(catColor);

  if (pieChart) pieChart.destroy();

  const ctx = document.getElementById("pie-chart").getContext("2d");
  pieChart = new Chart(ctx, {
    type: "doughnut",
    data: {
      labels,
      datasets: [{
        data: values,
        backgroundColor: colors,
        borderWidth: 3,
        borderColor: "#ffffff",
        hoverOffset: 12,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "62%",
      plugins: {
        legend: {
          position: "bottom",
          labels: {
            font: { family: "'DM Sans', sans-serif", size: 12 },
            padding: 16,
            color: "#7c6fa0",
            usePointStyle: true,
            pointStyleWidth: 10,
          },
        },
        tooltip: {
          callbacks: {
            label: ctx => `  ₹${Number(ctx.raw).toLocaleString("en-IN")}`,
          },
        },
      },
    },
  });
}

function renderBarChart(monthlyData) {
  const labels = Object.keys(monthlyData).map(m => {
    const [yr, mo] = m.split("-");
    return new Date(yr, mo - 1).toLocaleString("en-IN", { month: "short", year: "numeric" });
  });
  const values = Object.values(monthlyData);

  if (barChart) barChart.destroy();

  const ctx = document.getElementById("bar-chart").getContext("2d");
  barChart = new Chart(ctx, {
    type: "bar",
    data: {
      labels,
      datasets: [{
        label: "Monthly Spending",
        data: values,
        backgroundColor: "rgba(167,139,250,.7)",
        borderColor:      "#a78bfa",
        borderWidth: 2,
        borderRadius: 8,
        borderSkipped: false,
        hoverBackgroundColor: "#c4b5fd",
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: ctx => `  ₹${Number(ctx.raw).toLocaleString("en-IN")}`,
          },
        },
      },
      scales: {
        x: {
          grid:  { display: false },
          ticks: { font: { family: "'DM Sans', sans-serif", size: 11 }, color: "#7c6fa0" },
        },
        y: {
          grid:  { color: "rgba(196,181,253,.2)" },
          ticks: {
            font: { family: "'DM Sans', sans-serif", size: 11 },
            color: "#7c6fa0",
            callback: v => "₹" + Number(v).toLocaleString("en-IN"),
          },
        },
      },
    },
  });
}

// ── Alerts ─────────────────────────────────────────────────

function renderAlerts(alerts) {
  const container = document.getElementById("alerts-list");
  if (!alerts || alerts.length === 0) {
    container.innerHTML = `<p class="empty-state">No alerts right now — you're on track! ✅</p>`;
    return;
  }
  container.innerHTML = alerts.map(a => `
    <div class="alert-item ${a.type}">
      <span class="alert-icon">${a.icon}</span>
      <span>${a.msg}</span>
    </div>
  `).join("");
}

// ── Recent Transactions 

function renderRecent(txList) {
  const container = document.getElementById("recent-list");
  if (!txList || txList.length === 0) {
    container.innerHTML = `<p class="empty-state">No transactions yet.</p>`;
    return;
  }
  container.innerHTML = txList.map(tx => `
    <div class="tx-row">
      <div class="tx-left">
        <span class="cat-dot" style="background:${catColor(tx.category)}"></span>
        <div class="tx-info">
          <p class="tx-cat">${tx.category}</p>
          <p class="tx-desc">${tx.description || "—"}</p>
        </div>
      </div>
      <span class="tx-date">${tx.date}</span>
      <span class="tx-amt">${rupee(tx.amount)}</span>
    </div>
  `).join("");
}

// ── Chart Tab Switching 

document.querySelectorAll(".tab-btn").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");

    const tab = btn.dataset.tab;
    document.getElementById("tab-pie").classList.toggle("hidden", tab !== "pie");
    document.getElementById("tab-bar").classList.toggle("hidden", tab !== "bar");
  });
});

// ── Expense Form Submission

const form     = document.getElementById("expense-form");
const msgEl    = document.getElementById("form-msg");
const submitEl = document.getElementById("submit-btn");

// Pre-fill date to today
document.getElementById("exp-date").valueAsDate = new Date();

form.addEventListener("submit", async e => {
  e.preventDefault();

  const payload = {
    date:        document.getElementById("exp-date").value,
    amount:      document.getElementById("exp-amount").value,
    category:    document.getElementById("exp-category").value,
    description: document.getElementById("exp-desc").value,
  };

  // Show spinner
  submitEl.querySelector(".btn-text").classList.add("hidden");
  submitEl.querySelector(".btn-spinner").classList.remove("hidden");
  submitEl.disabled = true;

  try {
    const res  = await fetch("/add", {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    JSON.stringify(payload),
    });
    const data = await res.json();

    msgEl.className = "form-msg " + (data.success ? "success" : "error");
    msgEl.textContent = data.success ? "✓ Expense added!" : data.error || "Something went wrong.";
    toggle(msgEl, true);

    if (data.success) {
      form.reset();
      document.getElementById("exp-date").valueAsDate = new Date();
      await loadDashboard();
      setTimeout(() => toggle(msgEl, false), 3000);
    }
  } catch (err) {
    msgEl.className  = "form-msg error";
    msgEl.textContent = "Network error — please try again.";
    toggle(msgEl, true);
  } finally {
    submitEl.querySelector(".btn-text").classList.remove("hidden");
    submitEl.querySelector(".btn-spinner").classList.add("hidden");
    submitEl.disabled = false;
  }
});

// ── Budget Modal

const budgetModal    = document.getElementById("budget-modal");
const openBudgetBtn  = document.getElementById("open-budget-modal");
const closeBudgetBtn = document.getElementById("close-budget-modal");
const saveBudgetBtn  = document.getElementById("save-budget-btn");
const budgetInput    = document.getElementById("budget-input");

openBudgetBtn.addEventListener("click",  () => toggle(budgetModal, true));
closeBudgetBtn.addEventListener("click", () => toggle(budgetModal, false));
budgetModal.addEventListener("click", e => { if (e.target === budgetModal) toggle(budgetModal, false); });

saveBudgetBtn.addEventListener("click", async () => {
  const val = parseFloat(budgetInput.value);
  if (!val || val <= 0) { alert("Please enter a valid budget amount."); return; }

  try {
    const res = await fetch("/set-budget", {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    JSON.stringify({ budget: val }),
    });
    const data = await res.json();
    if (data.success) {
      toggle(budgetModal, false);
      budgetInput.value = "";
      await loadDashboard();
    }
  } catch (err) {
    console.error("Budget save error:", err);
  }
});

// ── Bootstrap
loadDashboard();
