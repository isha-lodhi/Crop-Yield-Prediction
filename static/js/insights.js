/* Chart.js initialization and filter toggles for the Insights page */

const GREEN_DEEP = "#1B4332";
const GREEN_MID = "#2D6A4F";
const WHEAT_GOLD = "#E9C46A";
const WHEAT_DARK = "#C99A2E";

let cropChartInstance = null;
let stateChartInstance = null;
let seasonChartInstance = null;
let rainfallChartInstance = null;

function toggleButtons(allBtnId, exclBtnId, exclCoconut) {
  document.getElementById(allBtnId).classList.toggle("active", !exclCoconut);
  document.getElementById(exclBtnId).classList.toggle("active", exclCoconut);
}

function buildBarChart(canvasId, series, barColor, horizontal = false) {
  const ctx = document.getElementById(canvasId).getContext("2d");
  return new Chart(ctx, {
    type: "bar",
    data: {
      labels: series.labels,
      datasets: [
        {
          label: "Average Yield",
          data: series.values,
          backgroundColor: barColor,
          borderRadius: 6,
          maxBarThickness: 32,
        },
      ],
    },
    options: {
      indexAxis: horizontal ? "y" : "x",
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (ctx) => `Avg Yield: ${Number(ctx.raw).toLocaleString(undefined, { maximumFractionDigits: 2 })}`,
          },
        },
      },
      scales: {
        x: {
          grid: { display: horizontal },
          ticks: { color: "#55665d", font: { size: 11 } },
        },
        y: {
          grid: { display: !horizontal },
          ticks: { color: "#1b2a22", font: { size: 11 } },
        },
      },
    },
  });
}

function buildRainfallChart(points) {
  const ctx = document.getElementById("rainfallChart").getContext("2d");
  return new Chart(ctx, {
    type: "scatter",
    data: {
      datasets: [
        {
          label: "Crop Records",
          data: points,
          backgroundColor: "rgba(45, 106, 79, 0.55)",
          borderColor: GREEN_DEEP,
          borderWidth: 1,
          pointRadius: 4,
          pointHoverRadius: 6,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (ctx) => {
              const p = ctx.raw;
              return `${p.crop}: Rainfall ${p.x} mm, Yield ${Number(p.y).toFixed(2)}`;
            },
          },
        },
      },
      scales: {
        x: {
          title: { display: true, text: "Annual Rainfall (mm)", color: "#1b2a22", font: { weight: "600" } },
          ticks: { color: "#55665d" },
        },
        y: {
          title: { display: true, text: "Yield", color: "#1b2a22", font: { weight: "600" } },
          ticks: { color: "#55665d" },
        },
      },
    },
  });
}

function updateCropChart(exclCoconut) {
  toggleButtons("cropAllBtn", "cropExclBtn", exclCoconut);
  const series = exclCoconut ? window.INSIGHTS_DATA.crop_excl : window.INSIGHTS_DATA.crop_all;
  if (cropChartInstance) cropChartInstance.destroy();
  cropChartInstance = buildBarChart("cropChart", series, GREEN_MID, true);
}

function updateStateChart(exclCoconut) {
  toggleButtons("stateAllBtn", "stateExclBtn", exclCoconut);
  const series = exclCoconut ? window.INSIGHTS_DATA.state_excl : window.INSIGHTS_DATA.state_all;
  if (stateChartInstance) stateChartInstance.destroy();
  stateChartInstance = buildBarChart("stateChart", series, GREEN_DEEP, true);
}

function updateSeasonChart(exclCoconut) {
  toggleButtons("seasonAllBtn", "seasonExclBtn", exclCoconut);
  const series = exclCoconut ? window.INSIGHTS_DATA.season_excl : window.INSIGHTS_DATA.season_all;
  if (seasonChartInstance) seasonChartInstance.destroy();
  seasonChartInstance = buildBarChart("seasonChart", series, WHEAT_DARK, false);
}

function updateRainfallChart(exclCoconut) {
  toggleButtons("rainAllBtn", "rainExclBtn", exclCoconut);
  const points = exclCoconut ? window.INSIGHTS_DATA.rainfall_excl : window.INSIGHTS_DATA.rainfall_all;
  if (rainfallChartInstance) rainfallChartInstance.destroy();
  rainfallChartInstance = buildRainfallChart(points);
}

document.addEventListener("DOMContentLoaded", () => {
  if (typeof Chart === "undefined" || !window.INSIGHTS_DATA) return;
  updateCropChart(false);
  updateStateChart(false);
  updateSeasonChart(false);
  updateRainfallChart(false);
});
