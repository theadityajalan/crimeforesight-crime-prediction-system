const state = { charts: {}, analytics: null, hotspots: null, models: null };
const palette = ["#35a7ff", "#39f4d5", "#ff4d8d", "#ffbd4a", "#a06bff", "#33d17a", "#f87171", "#67e8f9"];

document.addEventListener("DOMContentLoaded", () => {
    bindNavigation();
    bindPrediction();
    document.getElementById("refresh-btn").addEventListener("click", loadDashboard);
    loadDashboard();
});

function showLoading(active) {
    document.getElementById("loading").classList.toggle("active", active);
}

function bindNavigation() {
    document.querySelectorAll(".nav-item").forEach((button) => {
        button.addEventListener("click", () => {
            document.querySelectorAll(".nav-item").forEach((item) => item.classList.remove("active"));
            document.querySelectorAll(".page").forEach((page) => page.classList.remove("active"));
            button.classList.add("active");
            document.getElementById(button.dataset.page).classList.add("active");
            document.getElementById("page-title").textContent = button.textContent;
        });
    });
}

async function api(path, options = {}) {
    const response = await fetch(path, {
        headers: { "Content-Type": "application/json" },
        ...options,
    });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.message || "Request failed");
    return payload.data;
}

async function loadDashboard() {
    showLoading(true);
    try {
        const [kpis, analytics, hotspots, models] = await Promise.all([
            api("/api/kpis"),
            api("/api/analytics"),
            api("/api/hotspots"),
            api("/api/model-performance"),
        ]);
        state.analytics = analytics;
        state.hotspots = hotspots.hotspots;
        state.models = models;
        renderKpis(kpis);
        renderAnalytics(analytics);
        renderHotspots(state.hotspots);
        renderModels(models);
    } finally {
        showLoading(false);
    }
}

function renderKpis(kpis) {
    animateNumber("kpi-total", kpis.total_records);
    animateNumber("kpi-risk", kpis.high_risk_cases);
    animateNumber("kpi-areas", kpis.active_areas);
    document.getElementById("kpi-solved").textContent = `${kpis.solved_rate}%`;
    document.getElementById("risk-score").textContent = `${kpis.critical_delta}%`;
    document.querySelector(".risk-ring").style.setProperty("--risk", `${Math.min(100, kpis.critical_delta * 4)}%`);
}

function animateNumber(id, target) {
    const element = document.getElementById(id);
    const duration = 900;
    const start = performance.now();
    const formatter = new Intl.NumberFormat("en-IN");
    function frame(now) {
        const progress = Math.min((now - start) / duration, 1);
        element.textContent = formatter.format(Math.floor(target * progress));
        if (progress < 1) requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
}

function renderAnalytics(data) {
    chart("monthChart", "line", data.crime_by_month, "Monthly cases");
    chart("typeChart", "doughnut", data.crime_type_distribution, "Crime types");
    chart("hotspotChart", "bar", data.hotspot_ranking, "Risk score");
    chart("areaChart", "bar", data.crime_by_area, "Area volume");
    chart("dayChart", "radar", data.crime_by_day, "Day pattern");
    chart("hourChart", "line", data.crime_by_hour, "Hourly cases");
    chart("severityChart", "polarArea", data.crime_severity_distribution, "Severity");
    renderRecentCases(data.recent_cases);
}

function chart(id, type, series, label) {
    const ctx = document.getElementById(id);
    if (!ctx) return;
    if (state.charts[id]) state.charts[id].destroy();
    state.charts[id] = new Chart(ctx, {
        type,
        data: {
            labels: series.labels,
            datasets: [{
                label,
                data: series.values,
                borderColor: "#39f4d5",
                backgroundColor: type === "line" ? "rgba(57,244,213,.18)" : palette,
                borderWidth: 2,
                tension: 0.36,
                fill: type === "line",
            }],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { labels: { color: "#cbd7e8" } } },
            scales: type === "doughnut" || type === "polarArea" || type === "radar" ? {} : {
                x: { ticks: { color: "#93a4bd" }, grid: { color: "rgba(255,255,255,.06)" } },
                y: { ticks: { color: "#93a4bd" }, grid: { color: "rgba(255,255,255,.06)" } },
            },
        },
    });
}

function renderRecentCases(cases) {
    const body = document.getElementById("recent-table");
    body.innerHTML = cases.map((item) => `
        <tr>
            <td>${item.date}</td>
            <td>${item.area_name}</td>
            <td>${item.crime_type}</td>
            <td><span class="badge ${item.crime_severity}">${item.crime_severity}</span></td>
            <td>${item.weather}</td>
            <td>${item.crime_solved_flag ? "Solved" : "Open"}</td>
        </tr>
    `).join("");
}

function renderHotspots(items) {
    const heatmap = document.getElementById("heatmap");
    heatmap.innerHTML = items.map((item) => `
        <div class="heat-cell risk-${item.risk_level.toLowerCase()}">
            <strong>${item.area_name}</strong>
            <span>${item.city} | Score ${item.risk_score}</span>
            <span>${item.total_cases.toLocaleString("en-IN")} cases</span>
        </div>
    `).join("");

    document.getElementById("hotspot-table").innerHTML = items.map((item) => `
        <tr>
            <td>${item.area_name}</td>
            <td>${item.city}</td>
            <td>${item.total_cases.toLocaleString("en-IN")}</td>
            <td>${item.severe_cases.toLocaleString("en-IN")}</td>
            <td>${item.risk_score}</td>
            <td><span class="badge ${item.risk_level}">${item.risk_level}</span></td>
        </tr>
    `).join("");
}

function renderModels(payload) {
    const metrics = payload.metrics || [];
    chart("modelChart", "bar", {
        labels: metrics.map((item) => item.model_name),
        values: metrics.map((item) => item.accuracy),
    }, "Accuracy");

    document.getElementById("model-table").innerHTML = metrics.map((item) => `
        <tr>
            <td>${item.model_name}</td>
            <td>${percent(item.accuracy)}</td>
            <td>${percent(item.precision)}</td>
            <td>${percent(item.recall)}</td>
            <td>${percent(item.f1_score)}</td>
        </tr>
    `).join("");

    const best = metrics[0] || {};
    const features = best.feature_importance || [];
    document.getElementById("feature-list").innerHTML = features.map((item) => `
        <div class="feature-item">
            <span>${item.feature}</span>
            <strong>${Math.round(item.importance * 100)}%</strong>
            <div class="bar"><span style="width:${Math.max(4, item.importance * 100)}%"></span></div>
        </div>
    `).join("");
}

function percent(value) {
    return `${(Number(value) * 100).toFixed(2)}%`;
}

function bindPrediction() {
    document.getElementById("prediction-form").addEventListener("submit", async (event) => {
        event.preventDefault();
        const form = new FormData(event.currentTarget);
        const payload = Object.fromEntries(form.entries());
        try {
            const result = await api("/api/predict", { method: "POST", body: JSON.stringify(payload) });
            document.getElementById("pred-severity").textContent = `${result.predicted_severity} Risk`;
            document.getElementById("pred-confidence").textContent = `${result.confidence}%`;
            document.getElementById("pred-risk").textContent = `${result.risk_score} | ${result.risk_level}`;
            document.getElementById("probabilities").innerHTML = Object.entries(result.probabilities).map(([name, value]) => `
                <div class="prob-row">
                    <span>${name}</span>
                    <div class="bar"><span style="width:${value}%"></span></div>
                    <strong>${value}%</strong>
                </div>
            `).join("");
        } catch (error) {
            document.getElementById("pred-severity").textContent = error.message;
        }
    });
}
